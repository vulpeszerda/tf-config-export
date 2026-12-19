.tickets as $t
| [ $t[] | select(.to == "/Leader" and .kind == "directive" and .trace != null) ] as $d
| ($d | map({key: .trace, value: .runs}) | from_entries) as $wake
| [ $t[] | select(.trace != null) | select(.trace as $tr | $wake | has($tr)) ] as $f
| ($d | length) as $n
| ([$f[].cost_usd] | add // 0) as $cost
| ([$f[] | select(.to == "/Leader") | .cost_usd] | add // 0) as $lcost
| if $n == 0 then "지시 흐름 0개"
  else "지시 흐름 \($n)개 · 지시당 Leader 깨어남 \(([$d[].runs] | add) / $n * 10 | round / 10)번 · 흐름당 비용 $\($cost / $n * 100 | round / 100) (Leader 몫 \(if $cost > 0 then ($lcost / $cost * 100 | round) else 0 end)%)"
  end
