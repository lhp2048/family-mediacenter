# POSIX helpers: write/remove ~/.mxonepeer/services/<id>.json
# Usage from install dir: ROOT must be set to install directory containing product.json

mxonepeer_json_field() {
  # $1 = field name
  sed -n "s/.*\"$1\"[[:space:]]*:[[:space:]]*\"\\([^\"]*\\)\".*/\\1/p" "$ROOT/product.json" | head -n 1
}

mxonepeer_json_number() {
  sed -n "s/.*\"$1\"[[:space:]]*:[[:space:]]*\\([0-9][0-9]*\\).*/\\1/p" "$ROOT/product.json" | head -n 1
}

mxonepeer_json_escape() {
  printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g'
}

mxonepeer_write_record() {
  _id=$(mxonepeer_json_field id)
  case "$_id" in
    ""|*[!A-Za-z0-9_-]*)
      echo "product.json id 不正确" >&2
      return 1
      ;;
  esac
  _record_dir="${MXONEPEER_SERVICES_DIR:-$HOME/.mxonepeer/services}"
  _dest="$_record_dir/$_id.json"
  mkdir -p "$_record_dir"
  _now=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  _installed_at=$_now
  if [ -f "$_dest" ]; then
    _prev=$(sed -n 's/.*"installedAt"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' "$_dest" | head -n 1)
    if [ -n "$_prev" ]; then
      _installed_at=$_prev
    fi
  fi
  _port=$(mxonepeer_json_number port)
  if [ -z "$_port" ]; then
    _port=0
  fi
  _health=$(mxonepeer_json_field healthPath)
  if [ -z "$_health" ]; then
    _health="/"
  fi
  _tmp="$_dest.tmp"
  cat > "$_tmp" <<EOF
{
  "productId": "$(mxonepeer_json_escape "$_id")",
  "title": "$(mxonepeer_json_escape "$(mxonepeer_json_field title)")",
  "subtitle": "$(mxonepeer_json_escape "$(mxonepeer_json_field subtitle)")",
  "version": "$(mxonepeer_json_escape "$(mxonepeer_json_field version)")",
  "installDir": "$(mxonepeer_json_escape "$ROOT")",
  "port": $_port,
  "healthPath": "$(mxonepeer_json_escape "$_health")",
  "serviceScript": "service.sh",
  "installedAt": "$_installed_at",
  "updatedAt": "$_now"
}
EOF
  mv "$_tmp" "$_dest"
}

mxonepeer_remove_record() {
  _id=$(mxonepeer_json_field id)
  case "$_id" in
    ""|*[!A-Za-z0-9_-]*)
      return 0
      ;;
  esac
  _record_dir="${MXONEPEER_SERVICES_DIR:-$HOME/.mxonepeer/services}"
  rm -f "$_record_dir/$_id.json"
}
