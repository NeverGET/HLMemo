#!/usr/bin/env bash
# OPERATOR TOOL (D-290, D-291; README.md in this folder): apply ONE project's reviewed part links of a question pass
# with `hlm links backfill`, dry run first. Run it only for records the verifier, the operator's hand check and the
# refuter all accepted (qpass.py links --refuter ... writes them as <pass-dir>/links/<slug>.jsonl).
#
#   bash tools/library/apply_links.sh <slug> <proposals.jsonl> [--apply] [--allow-whole]
#
# Without --apply it stops after the dry run. Fail closed:
# (0) the file is read ONCE into a 0600 snapshot whose sha256 is re-checked before every step; every record must be
#     `proposed`, of <slug>, `refuter_confirmed`, of part scope (whole only with --allow-whole), one per pair;
# (1) the snapshot is streamed into a 0600 temp file inside the api container (the CLI needs a real file there;
#     /dev/stdin is refused) and its sha256 is compared there;
# (2) the dry run must be unrejected and would link exactly every record (none dropped, none already linked);
# (3) only with --apply: the apply must write exactly that many links in ONE event.
# The temp file in the container is removed in every case (trap).
# Environment: HLM_OPS_STATE (the deploy state dir), HLM_OPS_SSH_CONFIG (default $HLM_OPS_STATE/ssh_config),
# HLM_OPS_HOST (default hlm-deploy), HLM_OPS_APP (default /opt/hlmemo/app), HLM_OPS_ENV (default /etc/hlmemo/prod.env).
set -euo pipefail

SLUG=${1:?usage: apply_links.sh <slug> <proposals.jsonl> [--apply] [--allow-whole]}
FILE=${2:?proposals file}
shift 2
APPLY=0 ALLOW_WHOLE=0
while [[ $# -gt 0 ]]; do
  case $1 in
    --apply) APPLY=1; shift ;;
    --allow-whole) ALLOW_WHOLE=1; shift ;;
    *) echo "unknown argument $1" >&2; exit 64 ;;
  esac
done
[[ $SLUG =~ ^[a-z0-9][a-z0-9-]{1,63}$ ]] || { echo "bad slug" >&2; exit 64; }
[[ -f $FILE ]] || { echo "proposals file not found: $FILE" >&2; exit 64; }
: "${HLM_OPS_STATE:?set HLM_OPS_STATE to the deploy state dir}"
CFG=${HLM_OPS_SSH_CONFIG:-$HLM_OPS_STATE/ssh_config}
HOST=${HLM_OPS_HOST:-hlm-deploy}
APP=${HLM_OPS_APP:-/opt/hlmemo/app}
ENVF=${HLM_OPS_ENV:-/etc/hlmemo/prod.env}
EXEC="cd $APP && HLM_ENV_FILE=$ENVF bash deploy/scripts/stack.sh exec -T api"
OUT=$(mktemp -d "${TMPDIR:-/tmp}/hlm-apply-links.XXXXXX")
chmod 700 "$OUT"
SNAP=$OUT/proposals.jsonl
( umask 077; cp "$FILE" "$SNAP" )
SNAP_SHA=$(shasum -a 256 "$SNAP" | cut -d' ' -f1)
same_snapshot() {
  [[ $(shasum -a 256 "$SNAP" | cut -d' ' -f1) == "$SNAP_SHA" ]] || { echo "the snapshot changed: stop" >&2; exit 1; }
}

# 0. the records, locally
N=$(python3 - "$SNAP" "$SLUG" "$ALLOW_WHOLE" <<'PY'
import json, sys
path, slug, allow_whole = sys.argv[1], sys.argv[2], sys.argv[3] == "1"
recs = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
bad = []
for i, r in enumerate(recs, 1):
    if r.get("status") != "proposed" or r.get("project") != slug:
        bad.append(f"record {i}: not a proposed record of {slug}")
    if r.get("refuter_confirmed") is not True:
        bad.append(f"record {i}: not refuter-confirmed")
    if r.get("scope") != "part" and not (allow_whole and r.get("scope") == "whole"):
        bad.append(f"record {i}: scope {r.get('scope')!r} (part only; whole needs --allow-whole)")
pairs = [(r.get("src_logical_id"), r.get("dst_logical_id")) for r in recs]
if len(set(pairs)) != len(pairs):
    bad.append("a pair appears twice")
if not recs:
    bad.append("no records")
for b in bad:
    print(b, file=sys.stderr)
if bad:
    sys.exit(1)
print(len(recs))
PY
)
RT=/tmp/hlm-links-$SLUG-$(python3 -c 'import secrets; print(secrets.token_hex(8))').jsonl
cleanup() {
  ssh -F "$CFG" "$HOST" "$EXEC rm -f $RT" </dev/null \
    || echo "WARNING: could not remove $RT in the api container: remove it by hand" >&2
}
trap cleanup EXIT
echo "apply_links: slug=$SLUG records=$N sha=${SNAP_SHA:0:12} apply=$APPLY container_file=$RT reports=$OUT" >&2

remote_sha() {
  [[ $(ssh -F "$CFG" "$HOST" "$EXEC sha256sum $RT" </dev/null | cut -d' ' -f1) == "$SNAP_SHA" ]] \
    || { echo "the container file differs from the snapshot: stop" >&2; exit 1; }
}

# 1. copy into the container (0600), then compare
same_snapshot
ssh -F "$CFG" "$HOST" "$EXEC sh -c 'umask 077 && cat > $RT'" <"$SNAP"
remote_sha

# 2. dry run: every check under the locks, then rolled back
same_snapshot
rc=0
ssh -F "$CFG" "$HOST" "$EXEC hlm links backfill --project $SLUG --apply --proposals $RT --dry-run --json" \
  </dev/null >"$OUT/preview.json" || rc=$?
if [[ $rc -ne 0 ]]; then
  echo "dry run FAIL (exit $rc; 65 = rejected: a stale head or an endpoint outside $SLUG):" >&2
  cat "$OUT/preview.json" >&2
  exit 1
fi
python3 - "$OUT/preview.json" "$N" <<'PY'
import json, sys
raw = open(sys.argv[1], encoding="utf-8").read()
d = json.loads(raw[raw.find("{"):])
n = int(sys.argv[2])
ok = (d.get("preview") is True and not d.get("rejected") and d.get("selected") == n
      and len(d.get("links") or []) == n and d.get("already_linked") == 0 and not d.get("dropped"))
print(f"dry run {'PASS' if ok else 'FAIL'}: selected {d.get('selected')}, would link {len(d.get('links') or [])} "
      f"of {n}, already linked {d.get('already_linked')}, dropped {d.get('dropped')}")
sys.exit(0 if ok else 1)
PY
if [[ $APPLY -ne 1 ]]; then
  echo "dry run only: nothing written (add --apply after the review)" >&2
  exit 0
fi

# 3. apply: ONE event
same_snapshot
remote_sha
ssh -F "$CFG" "$HOST" "$EXEC hlm links backfill --project $SLUG --apply --proposals $RT --json" \
  </dev/null >"$OUT/apply.json"
python3 - "$OUT/apply.json" "$N" <<'PY'
import json, sys
raw = open(sys.argv[1], encoding="utf-8").read()
d = json.loads(raw[raw.find("{"):])
ok = d.get("preview") is False and d.get("applied") == int(sys.argv[2]) and bool(d.get("event_id"))
print(f"apply {'PASS' if ok else 'FAIL'}: applied {d.get('applied')} event {d.get('event_id')}")
sys.exit(0 if ok else 1)
PY
