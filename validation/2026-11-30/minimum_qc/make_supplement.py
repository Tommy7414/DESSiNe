"""Assemble the small reviewer evidence note from recorded artifacts."""
from pathlib import Path
import json
import xml.etree.ElementTree as ET

P=Path(__file__).resolve().parent
ROOT=P.parents[2]
OLD=ROOT/'validation/2026-11-29'


def make():
    a=json.loads((OLD/'derived/analysis.json').read_text())
    sampling=json.loads((P/'sampling_table.json').read_text())
    sensitivity=json.loads((P/'landscape_sensitivity.json').read_text())
    nmda=json.loads((P/'nmda_units.json').read_text())
    bsi=json.loads((P/'bsi_availability.json').read_text())
    ci=json.loads((P/'remote_ci.json').read_text())
    current=P/'test_run_current.json'
    test=json.loads(current.read_text()) if current.exists() else None
    from dessine.validation.report_documents import test_sources_match_current
    junit=P/'tests-current.xml'
    cases=ET.parse(junit).findall('.//testcase') if junit.exists() else []
    failures=sum(c.find('failure') is not None or c.find('error') is not None for c in cases)
    tested=bool(test and test['exit_code']==0 and test['source_unchanged_during_tests'] and test_sources_match_current(test,ROOT) and cases and not failures)
    fixed_path=P/'fixed_event_summary.json'
    fixed=json.loads(fixed_path.read_text()) if fixed_path.exists() else dict(status='running',results=[])
    lines=['# Minimum QC supplementary evidence','',
        '本包整理既有結果並加入來源診斷及一個極小的固定事件 probe；不改正式模型、不重做 sampling bootstrap、不宣稱全面重現原模型。',
        '**審稿人的 published quantitative comparison 要求仍只得到部分回應。定性表不能取代尚未完成的原模型數值對照。**','',
        '## 1. Qualitative Model Benchmark','',
        '| Published signature | Reference | Actual DESSiNe evidence | Status |',
        '|---|---|---|---|',
        '| Stronger evidence improves accuracy | Wang 2013; Liu 2021 | 3.2→51.2%: unselective 0.769→1.000; mapped 0.696→1.000, conditional on accepted decisions; N=30 requested/cell | Supported descriptively in these configurations |',
        '| Stronger evidence generally reduces decision time | Wang 2013; Liu 2021 | Positive evidence 3.2→51.2%: unselective 559.9→274.7 ms; mapped 754.0→317.9 ms | Supported descriptively; not an absolute-RT match |',
        '| Inhibitory connectivity affects decision behavior | Liu 2021; within-implementation comparison | Same main protocol/seeds with different EI/IE weights changes decision time, accuracy and timeout summaries | Supported at a general level; not full mechanism replication |',
        '| BSI modulates speed–accuracy behavior | Wang 2013; Lo 2015 | No eligible identified BSI cohort; no new BSI behavioral batch | Not evaluated |',
        '| Central barrier-like projected landscape | Attractor-model comparison | Archived EI=IE=1.25 has positive local drift slopes over ±2/±5 Hz at 10/20/40-ms lags; other settings differ | Partial, cohort-specific descriptive support; not a stable-attractor proof |',
        '| Selective inhibition improves overall efficiency | Liu 2021 | Deadline-utility ratio 95% CI 0.683–0.893; eta interval unresolved (140/200 identified draws) | Not reproduced in this mapping |',
        '| Time-dependent opposing-attractor disappearance | Liu 2021 | Common symmetric state bins=0 under the specified early/late comparison | Unresolved |','',
        'Wang/Lo also use spiking models. Model-class differences alone do not explain away a missing benchmark; input, threshold, scale and implementation definitions must be compared explicitly.','',
        '## 2. Sampling：使用現有數據，不新增試驗','',
        '完整值見 SAMPLING.md / sampling_table.json。既有實用目標是 q95 NRMSE≤0.20 且至少160/200 bootstrap replicates有效；有效 replicate 尚需覆蓋至少80% finite-reference domain。抽樣有放回，先抽檔案再抽 trial；N不是每次的不同來源 trial 數。','',
        '| EI / IE, BG=300 ms | N=50: valid/200; q95 | N=100 | N=200 | Verdict under existing gate |',
        '|---|---|---|---|---|']
    for ei,ie in [(0.,0.),(.5,.5),(1.25,0.),(1.25,1.25)]:
        label=f'EI={ei}, IE={ie}, BG=300'
        rows=[r for r in sampling if r['cohort']==label]
        if not rows and ie==0.:rows=[r for r in sampling if r['cohort'].startswith(f'EI={ei}, IE=0, BG=300')]
        cells=[]
        for n in [50,100,200]:
            row=next((r for r in rows if r['n_requested']==n),None)
            cells.append('not available' if row is None else f"{row['valid_replicates']}/200; {row['q95_nrmse']:.4f}" if row['q95_nrmse'] is not None else f"{row['valid_replicates']}/200; NA")
        met=[str(r['n_requested']) for r in rows if r['precision_target_met']]
        lines.append(f"| {ei} / {ie} | {' | '.join(cells)} | {'met at '+', '.join(met) if met else 'not met'} |")
    lines += ['', 'NA不是零誤差。EI=1.25/IE=0 的 N=50 雖有 q95≈0.099，但只有5/200可用，因此不通過。EI=IE=1.25 的 N=50 也只有37/200可用。BG=200 ms 的6-trial cohort完全達不到十個不同trials/bin的validation support要求。',
        '全 cohort 是有限且重疊的參考曲線，並非真值；歷史版本、seed及population sizes未完整保存。這些結果不能推出「一律1000 trials就收斂」，也不能把100或200宣稱為通用足夠。','',
        '### Scale / geometry / drift / range 分開看','',
        '- 固定20-ms lag、bin由0.1→0.2→0.4 Hz：四個BG=300 cohorts在common-domain移除尺度後的shape NRMSE最大約0.0041；逐bin drift-sign agreement為0.918–1.000。這支持本次potential幾何對binning較不敏感，不等於每個微小root都穩健。',
        '- EI=IE=1.25 改變lag：scale約1.116/1.000/1.168；shape error約0.018/0/0.014；drift-sign agreement約0.930/1/0.911。中央±2與±5 Hz的slope皆正，保留局部repelling方向。',
        '- Unselective 改變lag：全域least-squares scale出現負值；shape error約0.336與0.291，drift-sign agreement約0.717與0.758。這不是單純的正尺度變化。支援範圍也從約[-37.05,37.95]變到[-34.35,34.45] Hz。',
        '- EI=1.25/IE=0 的中央±2-Hz slope在40-ms lag變號；不可概括稱其中央幾何對lag穩健。',
        '- 這些是fixed common-domain的描述性分析，沒有另訂事後成功門檻；詳細comparison-domain與coverage見landscape_sensitivity.json。圖形粗糙產生的局部零點不直接當作生物attractors。',
        '- **GUI 與 validation 門檻不同**：production plotting adapter目前min_trials=1；本次validation採10個不同trials/bin。稿件不能把後者寫成所有GUI輸出的預設保證。','',
        '## 3. Time-step / PoissonInput 診斷','',
        '| Setting | Coarse/fine requested N | Conditional accuracy at3.2% | Mean RT at0%, coarse→fine |',
        '|---|---:|---|---|',
        '| Unselective | 30 vs21 at0%;20 at3.2% | 0.769→0.778 | 537.5→694.3 ms (+29.2%) |',
        '| Mapped | 30 vs21 at0%;20 at3.2% | 0.696→0.850 | 728.9→985.8 ms (+35.2%) |','',
        'Mapped的0%-RT ratio 90%CI=[1.2614,1.4492]，超過原定upper ratio1.25；不能只歸因於power不足。Accuracy比較方向有改變，但小樣本與未決策選擇效應不允許宣稱真實方向反轉或步長穩健。',
        'Brian2 2.9.0 PoissonInput使用Binomial(N,rate×dt)。本模型N=1，E/I rates=1200/2400 Hz。在固定physical duration下，count mean保持相同，variance/ideal-Poisson則E:0.88→0.94、I:0.76→0.88。因此整網絡dt比較不是純Euler誤差測試。[官方原始碼](https://brian2.readthedocs.io/en/2.9.0/_modules/brian2/input/poissoninput.html)。','',
        '### 小型 fixed-event probe','',
        f"Status: {fixed['status']}. One seed=20261130, 2 connectivity settings ×2 steps, evidence=0% only.",
        '原PoissonInput在此probe暫停，使用reference0.1-ms Bernoulli event-count grid；兩個integration dt都在相同0.1-ms時間注入完全相同的voltage jumps。不是continuous-Poisson模型，也不是新BSI結果。原神經元及突觸方程檔案沒有更動。','',
        '| Condition | RT at0.1 ms | RT at0.05 ms | Fine/coarse ratio | Choice agreement |',
        '|---|---:|---:|---:|---|']
    for c in ['unselective','mapped_selective']:
        rs={r['dt_ms']:r for r in fixed['results'] if r['condition']==c}
        if .1 in rs and .05 in rs:
            lo,hi=rs[.1],rs[.05];ratio=hi['rt_ms']/lo['rt_ms'] if lo['rt_ms'] and hi['rt_ms'] is not None else None
            lines.append(f"| {c} | {lo['rt_ms']} | {hi['rt_ms']} | {ratio:.4f} | {lo['choice']==hi['choice']} |" if ratio is not None else f'| {c} | not jointly identified | | | |')
    lines += ['', '四次probe的輸入hash與count完全相同，狀態皆為finite；choice方向亦一致。Unselective的單次RT增加約1.0%，mapped-selective仍增加約31.5%，因此不能把所有步長差異歸因於外部輸入count不同。',
        '每個cell只有1個seed，不能估計population effect或證明先前29–35%的population-mean差異主要由Poisson離散化造成；neuron dynamics、內部spike/event timing、conditional selection及隨機變異仍未分離。不得用此probe宣稱convergence通過。輸入hash/counts與原始rate traces均保存。','',
        '## 4. NMDA：有明確不等價，尚未確認應如何修正','',
        '程式宣告v為`:1`，rest/reset/threshold數字為-0.07/-0.055/-0.05；Brian2不會替這個dimensionless expression檢查V/mV。現在的factor是`1/(1+0.001*exp(-0.062*v)/3.57)`。',
        'Wang2013所印方程圖片與Lo2015 Eq5使用mV與[Mg]=1.0mM，且**3.57在exponent裡**。這不只是一個可直接換V→mV的問題；目前程式把3.57放在exponent外。作者必須先確定目標是所印公式還是另一個magnesium-block形式，以及目前normalized voltage的物理校準，才可改模型。',
        '', '| Assumed physical voltage | Current raw expression | Printed Wang/Lo expression | Same-code algebra after mV/mM conversion (different from printed equation) |',
        '|---|---:|---:|---:|']
    for r in nmda['rows']:lines.append(f"| {r['assumed_physical_mV']} mV | {r['current_factor']:.6f} | {r['printed_Wang2013_Lo2015_equation_factor']:.6f} | {r['same_code_algebra_with_mV_and_1mM']:.6f} |")
    lines += ['', '這個對照以raw v的V-like解讀為條件，不等於作者已確認校準；數學表示不等價已可確認，卻不能單憑此斷言未重現結果的唯一原因。直接改factor也可能需要重調整原本經驗設定的conductance，不能把改前／改後資料合併。',
        '[Wang官方公式](https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0062379.e008&type=thumbnail)；[Lo2015全文](https://pmc.ncbi.nlm.nih.gov/articles/PMC4512247/)。','',
        '## 5. BSI 的最低限度結論','',
        f"已稽核85個原資料檔；另檢查{bsi['additional_files']}個legacy PKL，其中{bsi['additional_with_metadata']}個有metadata且無top_down=True，7個沒有足夠metadata。沒有適合做A/B/C比較的已識別BSI cohort。範圍只限本工作資料夾與提供的DESSiNe_main_source樹；不代表其他磁碟沒有資料。",
        '實際Ctr1/3→E為AMPA、Ctr2/4→E為GABA，屬feedforward arrangement。Wang2013本來也研究feedforward BSI，所以「沒有feedback」不能被說成與整篇Wang研究完全不相容；但feedback機制也不能宣稱已實作／驗證。',
        '另有mapping注意事項：BSI synapses既在on_pre使用`s += g`，又在current使用`g*s`，單一event對current的權重因此與g²成正比。S、R是目前程式的nominal controls，不能直接等同原文的linear conductance/current ratios。尚未有已驗證S/R reference pair時，任選三組只會形成exploratory demonstrations，不能補足原文benchmark。故本次最小回應撤回BSI已重現的宣稱，不製造未充分校準的新結果。','',
        '## 6. 自動化測試與遠端 CI','',
        f"Latest local record: {len(cases)} cases, failures/errors={failures}; current-source pass={tested}. See tests-current.log, tests-current.xml, test_run_current.json.",
        '前兩輪雖分別有79、84個case通過，但測試期間其他工作修改了source／新增測試，source guard判為inconclusive；記錄保留，不充當目前版本的通過證據。最後一輪以87個case重跑，source guard另行驗證；以上current-source pass才是最終判定。Coverage只量測core與validation，不代表完整GUI或跨平台驗證。',
        f"GitHub live inspection returned all {ci['total_count']} public runs; every returned workflow path is build.yml (PyInstaller). The local numerical-tests.yml is not present on remote main (404). Checked UTC: {ci['checked_utc']}.",
        'Remote build success ≠ numerical QC success。此版本的Numerical QC必須發布到同一commit再實際執行，才可引用成功run。這次僅read-only核對，未發布、push或dispatch workflow。',
        '[Public Actions history](https://github.com/Tommy7414/DESSiNe/actions)；[local workflow](<'+str(ROOT/'.github/workflows/numerical-tests.yml')+'>)。','',
        '## 7. 可直接用的 revision 文字與圖','',
        '- REVIEWER1_REPLY_SHORT.txt：可貼用的精簡英文QC回覆；提交前需將相應替換文字納入稿件。',
        '- REVIEWER1_REPLY.md：較完整的回覆、其他意見與提交清單。',
        '- QC_REPLACEMENT.tex：四項functional checks與實際數值限制，保留在QC。',
        '- METHOD_ESTIMATOR_REPLACEMENT.tex：修正lag normalization、trapezoid dx、U(0)=0與明確alignment；區分GUI與validation support門檻。',
        '- NETWORK_SCOPE_INSERT.tex：說明nominal S/R、feedforward範圍與NMDA表示差異。',
        '- FIGURE9_11_NOTES.md：修正歷史圖說；新圖採用可識別validation資料。',
        '- validation_behavior / validation_landscape_sampling / validation_window_support：PNG與SVG。','',
        '這些是最小、可查證的回應材料。尚未完成的原模型定量對照、BSI行為、NMDA目標方程確認與遠端Numerical QC，均不寫成已通過。']
    (P/'SUPPLEMENT.md').write_text('\n'.join(lines)+'\n')
    print('Supplement generated; current-source test pass:',tested,'fixed probe:',fixed['status'])


if __name__=='__main__':make()
