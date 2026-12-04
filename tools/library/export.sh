#!/usr/bin/env bash
# OPERATOR TOOL (D-290, D-291; README.md in this folder): the READ-ONLY export of a question pass. Writes
# <pass-dir>/questions-full.jsonl (the questions in --statuses with both items and their current heads) and
# <pass-dir>/withdrawn-pairs.jsonl (questions withdrawn in earlier passes). Nothing on the server changes.
#
#   bash tools/library/export.sh <pass-dir> [--statuses open[,expired,...]] [--account NAME --decision D-NNN]
#
# Isolation (D-275, D-292): the export covers ONE isolation group. By default that is the default group: the
# projects of every account and `librarian_cross_project = exclude` projects are left out, and only their counts
# are printed. `--account NAME` exports that one account's questions instead and needs `--decision D-NNN`, the decision
# in which Cemal allowed the operator to read that account; both are recorded in <pass-dir>/export-manifest.json.
#
# Fail closed: the session runs with default_transaction_read_only=on (PGOPTIONS) and export.sql's preamble stops
# when the session could write; every output line must parse as JSON; the files appear only when both parts
# succeeded, and an existing export in <pass-dir> is never overwritten.
# Environment: HLM_OPS_STATE (the deploy state dir), HLM_OPS_SSH_CONFIG (default $HLM_OPS_STATE/ssh_config),
# HLM_OPS_HOST (default hlm-deploy), HLM_OPS_APP (default /opt/hlmemo/app), HLM_OPS_ENV (default /etc/hlmemo/prod.env).
set -euo pipefail

DIR=${1:?usage: export.sh <pass-dir> [--statuses open,expired]}
shift
STATUSES=open ACCOUNT="" DECISION=""
while [[ $# -gt 0 ]]; do
  case $1 in
    --statuses) STATUSES=${2:?--statuses needs a value}; shift 2 ;;
    --account) ACCOUNT=${2:?--account needs a name}; shift 2 ;;
    --decision) DECISION=${2:?--decision needs a D-id}; shift 2 ;;
    *) echo "unknown argument $1" >&2; exit 64 ;;
  esac
done
[[ $STATUSES =~ ^[a-z_]+(,[a-z_]+)*$ ]] || { echo "--statuses: comma-separated lowercase names" >&2; exit 64; }
if [[ -n $ACCOUNT ]]; then
  [[ $ACCOUNT =~ ^[a-z0-9][a-z0-9-]{0,62}$ ]] || { echo "--account: a lowercase account name" >&2; exit 64; }
  [[ $DECISION =~ ^D-[0-9]+$ ]] || { echo "--account needs --decision D-NNN (the ruling for that account)" >&2; exit 64; }
else
  [[ -z $DECISION ]] || { echo "--decision is only for --account" >&2; exit 64; }
fi
: "${HLM_OPS_STATE:?set HLM_OPS_STATE to the deploy state dir}"
CFG=${HLM_OPS_SSH_CONFIG:-$HLM_OPS_STATE/ssh_config}
HOST=${HLM_OPS_HOST:-hlm-deploy}
APP=${HLM_OPS_APP:-/opt/hlmemo/app}
ENVF=${HLM_OPS_ENV:-/etc/hlmemo/prod.env}
SQL=$(dirname "$0")/export.sql
[[ -f $SQL ]] || { echo "export.sql not found next to export.sh" >&2; exit 64; }
mkdir -p "$DIR"
chmod 700 "$DIR"
for f in questions-full.jsonl withdrawn-pairs.jsonl export-manifest.json; do
  [[ ! -e $DIR/$f ]] || { echo "$DIR/$f exists: use a new pass dir" >&2; exit 64; }
done
OUT=$(mktemp -d "${TMPDIR:-/tmp}/hlm-qpass-export.XXXXXX")
chmod 700 "$OUT"
trap 'rm -rf "$OUT"' EXIT

# psql inside the db container, with the container's own credentials; single-quoted for the remote shell, so the
# variables expand in the container. Read-only at connection time; ON_ERROR_STOP makes any SQL error fatal.
PSQL='PGOPTIONS="-c default_transaction_read_only=on -c statement_timeout=120000" exec psql'
# shellcheck disable=SC2016  # the $POSTGRES_* variables are the container's: they must not expand here
PSQL+=' --username="$POSTGRES_USER" --dbname="$POSTGRES_DB" --no-psqlrc --quiet --no-align --tuples-only'
PSQL+=" --set=ON_ERROR_STOP=1 --set=statuses=$STATUSES --set=account=$ACCOUNT --file=-"
DBEXEC="cd $APP && HLM_ENV_FILE=$ENVF bash deploy/scripts/stack.sh exec -T db sh -c '$PSQL'"

section() {  # the preamble plus one section of export.sql
  awk -v want="$1" '/^-- @section /{cur=$3; next} cur=="preamble" || cur==want' "$SQL"
}

run() {  # <section> <output file>
  section "$1" >"$OUT/$1.sql"
  [[ -s $OUT/$1.sql ]] || { echo "export.sql has no section $1" >&2; exit 1; }
  ssh -F "$CFG" "$HOST" "$DBEXEC" <"$OUT/$1.sql" >"$OUT/$2"
  python3 - "$OUT/$2" <<'PY'
import json, sys
n = 0
with open(sys.argv[1], encoding="utf-8") as fh:
    for i, line in enumerate(fh, 1):
        if line.strip():
            try:
                json.loads(line)
            except json.JSONDecodeError:
                print(f"{sys.argv[1]}:{i}: not JSON: stop", file=sys.stderr)
                sys.exit(1)
            n += 1
print(f"{sys.argv[1].rsplit('/', 1)[-1]}: {n} rows")
PY
}

echo "export: statuses=$STATUSES group=${ACCOUNT:-default}${DECISION:+ ($DECISION)} host=$HOST -> $DIR" >&2
run questions questions-full.jsonl
run withdrawn withdrawn-pairs.jsonl
run left_out left-out.jsonl
python3 - "$OUT/left-out.jsonl" "$STATUSES" "$ACCOUNT" "$DECISION" >"$OUT/export-manifest.json" <<'MANIFEST'
import datetime
import json
import sys

rows = [json.loads(line) for line in open(sys.argv[1], encoding="utf-8") if line.strip()]
manifest = {
    "exported_at": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
    "statuses": sys.argv[2].split(","),
    "account": sys.argv[3] or None,
    "decision": sys.argv[4] or None,
    "left_out": rows,
}
print(json.dumps(manifest, indent=1))
for r in rows:
    print(f"left out ({r['group']}, {r['status']}): {r['questions']} questions", file=sys.stderr)
MANIFEST
( umask 077; cp "$OUT/questions-full.jsonl" "$OUT/withdrawn-pairs.jsonl" "$OUT/export-manifest.json" "$DIR/" )
echo "export PASS: $DIR" >&2
