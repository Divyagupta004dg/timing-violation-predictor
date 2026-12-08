# OpenSTA output with "ROW P D" / "MS n" markers -> P,D,wns,tns,worst_slack,ms
/^ROW /        { p=$2; d=$3; w=""; t=""; s=""; next }
/^wns /        { w=$NF; next }
/^tns /        { t=$NF; next }
/^worst slack/ { s=$NF; next }
/^MS /         { if (s ~ /^-?[0-9.]+$/) print p "," d "," w "," t "," s "," $2; else print "bad row P=" p " D=" d " ws=" s > "/dev/stderr" }
