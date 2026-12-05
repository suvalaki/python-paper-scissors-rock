# Default policy round robin

Context matching finished first at both match lengths. Its net score rose from +0.519 to +0.679 per round. In the longer matches, SARSA moved from fourth to second and Q-learning from sixth to third.

Each tournament used the same 16 packaged policies and seed 42. Every pair played once in each seat, giving 240 matches per tournament. Policies started fresh each match and could adapt between rounds. The short run covered 24,000 rounds and the long run covered 2,400,000.

## Standings

Rows follow the long-run ranking. A win earns one point, a loss costs one and a draw scores zero.

<table align="center">
<thead><tr><th rowspan="2">Policy</th><th colspan="5">100 rounds per match</th><th colspan="5">10,000 rounds per match</th></tr>
<tr><th>Rank</th><th>Wins</th><th>Losses</th><th>Draws</th><th>Score</th><th>Rank</th><th>Wins</th><th>Losses</th><th>Draws</th><th>Score</th></tr></thead>
<tbody>
<tr><th scope="row">context-matching</th><td align="right">1</td><td align="right">2,019</td><td align="right">462</td><td align="right">519</td><td align="right">+1,557</td><td align="right">1</td><td align="right">236,505</td><td align="right">32,778</td><td align="right">30,717</td><td align="right">+203,727</td></tr>
<tr><th scope="row">sarsa-standard</th><td align="right">4</td><td align="right">1,086</td><td align="right">422</td><td align="right">1,492</td><td align="right">+664</td><td align="right">2</td><td align="right">180,122</td><td align="right">38,936</td><td align="right">80,942</td><td align="right">+141,186</td></tr>
<tr><th scope="row">q-learning-standard</th><td align="right">6</td><td align="right">923</td><td align="right">423</td><td align="right">1,654</td><td align="right">+500</td><td align="right">3</td><td align="right">174,612</td><td align="right">40,159</td><td align="right">85,229</td><td align="right">+134,453</td></tr>
<tr><th scope="row">transition-response</th><td align="right">2</td><td align="right">1,626</td><td align="right">627</td><td align="right">747</td><td align="right">+999</td><td align="right">4</td><td align="right">167,733</td><td align="right">65,029</td><td align="right">67,238</td><td align="right">+102,704</td></tr>
<tr><th scope="row">counter-last</th><td align="right">3</td><td align="right">1,539</td><td align="right">862</td><td align="right">599</td><td align="right">+677</td><td align="right">5</td><td align="right">148,821</td><td align="right">96,958</td><td align="right">54,221</td><td align="right">+51,863</td></tr>
<tr><th scope="row">outcome-conditioned</th><td align="right">5</td><td align="right">1,399</td><td align="right">813</td><td align="right">788</td><td align="right">+586</td><td align="right">6</td><td align="right">145,355</td><td align="right">94,081</td><td align="right">60,564</td><td align="right">+51,274</td></tr>
<tr><th scope="row">windowed-frequency</th><td align="right">9</td><td align="right">1,225</td><td align="right">986</td><td align="right">789</td><td align="right">+239</td><td align="right">7</td><td align="right">126,305</td><td align="right">114,547</td><td align="right">59,148</td><td align="right">+11,758</td></tr>
<tr><th scope="row">recency-weighted</th><td align="right">7</td><td align="right">1,341</td><td align="right">1,006</td><td align="right">653</td><td align="right">+335</td><td align="right">8</td><td align="right">129,672</td><td align="right">120,682</td><td align="right">49,646</td><td align="right">+8,990</td></tr>
<tr><th scope="row">win-stay-lose-counter</th><td align="right">8</td><td align="right">1,128</td><td align="right">812</td><td align="right">1,060</td><td align="right">+316</td><td align="right">9</td><td align="right">110,740</td><td align="right">104,953</td><td align="right">84,307</td><td align="right">+5,787</td></tr>
<tr><th scope="row">random</th><td align="right">11</td><td align="right">1,031</td><td align="right">939</td><td align="right">1,030</td><td align="right">+92</td><td align="right">10</td><td align="right">100,416</td><td align="right">99,795</td><td align="right">99,789</td><td align="right">+621</td></tr>
<tr><th scope="row">cumulative-frequency</th><td align="right">10</td><td align="right">1,196</td><td align="right">1,009</td><td align="right">795</td><td align="right">+187</td><td align="right">11</td><td align="right">120,926</td><td align="right">122,831</td><td align="right">56,243</td><td align="right">-1,905</td></tr>
<tr><th scope="row">imitate-winner</th><td align="right">12</td><td align="right">307</td><td align="right">647</td><td align="right">2,046</td><td align="right">-340</td><td align="right">12</td><td align="right">33,088</td><td align="right">87,316</td><td align="right">179,596</td><td align="right">-54,228</td></tr>
<tr><th scope="row">mirror-last</th><td align="right">13</td><td align="right">131</td><td align="right">554</td><td align="right">2,315</td><td align="right">-423</td><td align="right">13</td><td align="right">14,613</td><td align="right">88,661</td><td align="right">196,726</td><td align="right">-74,048</td></tr>
<tr><th scope="row">fixed-rock</th><td align="right">14</td><td align="right">269</td><td align="right">1,803</td><td align="right">928</td><td align="right">-1,534</td><td align="right">14</td><td align="right">27,948</td><td align="right">200,511</td><td align="right">71,541</td><td align="right">-172,563</td></tr>
<tr><th scope="row">fixed-paper</th><td align="right">15</td><td align="right">310</td><td align="right">2,008</td><td align="right">682</td><td align="right">-1,698</td><td align="right">15</td><td align="right">27,855</td><td align="right">221,748</td><td align="right">50,397</td><td align="right">-193,893</td></tr>
<tr><th scope="row">fixed-scissors</th><td align="right">16</td><td align="right">288</td><td align="right">2,445</td><td align="right">267</td><td align="right">-2,157</td><td align="right">16</td><td align="right">28,164</td><td align="right">243,890</td><td align="right">27,946</td><td align="right">-215,726</td></tr></tbody>
</table>

<p align="center">
  <a href="default-normalized-scores.svg"><img src="default-normalized-scores.svg" alt="Two horizontal bars per policy comparing net score per round."></a><br>
  <em>Normalized score = (wins − losses) / rounds played. Each policy played 3,000 rounds in the short run and 300,000 in the long run.</em>
</p>

## Win percentage by opponent

Read across a row to see how often that policy beat each opponent. Both heatmaps use the same policy order and color scale. Draws count in the denominator.

<p align="center">
  <a href="default-win-percentages.svg"><img src="default-win-percentages.svg" alt="Win percentages by opponent in the short matches."></a><br>
  <em>100 rounds per match · 200 rounds per opponent across both seats.</em>
</p>

<p align="center">
  <a href="default-win-percentages-10000.svg"><img src="default-win-percentages-10000.svg" alt="Win percentages by opponent in the long matches."></a><br>
  <em>10,000 rounds per match · 20,000 rounds per opponent across both seats. Cell labels are rounded to one decimal.</em>
</p>

## Reproduce

The [100-round JSON](default-round-robin.json) and [10,000-round JSON](default-round-robin-10000.json) contain every fixture, the standings and the win-percentage matrices. From the repository root, use the packaged defaults with an empty user manifest.

```sh
uv run --locked --group learning rock-paper-scissors round-robin --policies fixed-rock,fixed-paper,fixed-scissors,random,mirror-last,counter-last,win-stay-lose-counter,imitate-winner,cumulative-frequency,windowed-frequency,recency-weighted,outcome-conditioned,transition-response,context-matching,sarsa-standard,q-learning-standard --rounds 100 --seed 42 --output artifacts/default-round-robin.json
uv run --locked --group learning rock-paper-scissors round-robin --policies fixed-rock,fixed-paper,fixed-scissors,random,mirror-last,counter-last,win-stay-lose-counter,imitate-winner,cumulative-frequency,windowed-frequency,recency-weighted,outcome-conditioned,transition-response,context-matching,sarsa-standard,q-learning-standard --rounds 10000 --seed 42 --output artifacts/default-round-robin-10000.json
```
