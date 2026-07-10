---
description: Group a feature's TCs by a column, sort into groups, and shade each group a light color
---
<!-- 사용 예: /group-tcs Component
     → TC를 Component 기준으로 그룹핑·정렬 후 그룹별 연한 색으로 색칠
        (인자 생략 시 Component 기본. Section / Feature 도 가능) -->
Use the group-tcs skill to group the current feature's TCs by `$ARGUMENTS` (default: Component),
sort rows into those groups, and shade each group with a light pastel color. Reordering is safe —
results/tickets are keyed by the TC ID column, not the row.
