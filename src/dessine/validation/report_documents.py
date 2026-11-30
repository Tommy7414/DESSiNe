"""Human-readable QC evidence; claims are generated from recorded outcomes."""
from __future__ import annotations
import json
import platform
import sys
from importlib.metadata import version
from pathlib import Path
import xml.etree.ElementTree as ET
from .audit import verify_originals
from .data_io import write_json,sha256_file


def test_sources_match_current(test_run,root):
    """Only associate a saved test outcome with the exact tested source tree."""
    saved=(test_run or {}).get('source_sha256')
    if not saved:return None
    root=Path(root)
    files=[p for folder in ['src','tests','examples','scripts'] for p in sorted((root/folder).rglob('*.py'))]
    current={str(p.relative_to(root)):sha256_file(p) for p in files}
    return current==saved


def create_documents(output):
    output=Path(output); result=json.loads((output/'derived'/'analysis.json').read_text())
    audit=json.loads((output/'legacy_audit.json').read_text())
    original_check=verify_originals(audit);write_json(output/'original_integrity_final.json',original_check)
    exp_path=output/'new_simulations'/'experiment.json'
    exp=json.loads(exp_path.read_text()) if exp_path.exists() else {}
    superseded=len(list((output/'new_simulations/v1_snapshot/trials').glob('*.npz')))
    alignment_path=output/'legacy_alignment_audit.json'
    alignment=json.loads(alignment_path.read_text()) if alignment_path.exists() else None
    tests=dict(status='not_yet_recorded',tests=0,failures=None,errors=None,skipped=None)
    junit=output/'tests_junit.xml'
    if junit.exists():
        root=ET.parse(junit).getroot();cases=root.findall('.//testcase')
        failures=len(root.findall('.//failure'));errors=len(root.findall('.//error'))
        skipped=len(root.findall('.//skipped'))
        tests=dict(status='passed' if not failures and not errors and cases else 'failed',tests=len(cases),failures=failures,errors=errors,skipped=skipped)
    coverage=None
    if (output/'coverage.xml').exists():
        cov=ET.parse(output/'coverage.xml').getroot()
        coverage=dict(line_rate=float(cov.attrib['line-rate']),branch_rate=float(cov.attrib.get('branch-rate',0)),
                      measured_files=[c.attrib['filename'] for c in cov.findall('.//class')],scope='dessine.core and dessine.validation; GUI modules are not measured')
    test_run=json.loads((output/'test_run.json').read_text()) if (output/'test_run.json').exists() else None
    negative_path=output/'negative_controls.json'
    negative=json.loads(negative_path.read_text()) if negative_path.exists() else []
    noise_path=output/'poisson_discretization.json'
    noise=json.loads(noise_path.read_text()) if noise_path.exists() else None
    if test_run and test_run['exit_code']!=0:tests['status']='failed'
    if test_run and not test_run.get('source_unchanged_during_tests',True):tests['status']='source_changed_during_test_run'
    source_root=Path(__file__).parents[2]
    source_identity=test_sources_match_current(test_run,source_root.parent)
    if tests['status']=='passed' and source_identity is not True:
        tests['status']='stale_test_results' if source_identity is False else 'test_source_identity_unavailable'
    tests['tested_sources_match_current']=source_identity
    hashes={str(p.relative_to(source_root)):sha256_file(p) for p in sorted(source_root.rglob('*.py'))}
    packages={}
    for name in ['Brian2','numpy','scipy','pandas','matplotlib','pytest','coverage','pytest-cov']:
        try:packages[name]=version(name)
        except Exception:packages[name]='not installed in report environment'
    evidence=dict(python=sys.version,platform=platform.platform(),packages=packages,tests=tests,coverage=coverage,
        source_sha256=hashes,original_files_verified=len(original_check),ci_status='configuration supplied; remote GitHub Actions not executed',
        simulation_status=exp.get('status','in_progress'),new_trials=result['total_new_trials'],
        test_execution=test_run,negative_controls=negative,poisson_input_discretization=noise,superseded_pilot_checkpoints=superseded,
        superseded_reason='Pre-final controller checkpoints retained separately; duplicate pilot seeds are not independent additional evidence.')
    write_json(output/'evidence_manifest.json',evidence)
    def number(value,precision=3):return 'undefined' if value is None else f'{value:.{precision}f}'
    lines=['# DESSiNe QC 驗證報告','',
        '本報告區分程式數值正確性、DESSiNe 設定下的定性一致性，以及原論文的定量重現。附文中的建議不是已驗證的結果。','',
        f"原始資料：{len(original_check)} 個檔案，{audit['total_trials']} trials；本次最後核對 SHA256 與修改時間全部一致。原始檔沒有被覆寫。",
        f"自動化測試：{tests['status']}；{tests['tests']} tests，failures={tests['failures']}，errors={tests['errors']}。",
        f"新模擬狀態：{exp.get('status','in_progress')}；已保存 {result['total_new_trials']} trials；finite-state checks 通過 {result['finite_state_trials']}。",'']
    lines += [f'另保留 {superseded} 個早期 controller 版本的 pilot checkpoints；它們未與正式版本合併，也未當成額外獨立 trials。','']
    if negative:
        lines += [f"隔離副本中的錯誤注入：{sum(bool(n.get('rejected_by_assertion')) for n in negative)}/{len(negative)} 個故意錯誤被 assertion 攔下（積分符號、bin width、背景時間扣除）；詳見 negative_controls.json。",'']
    if coverage:lines += [f"測得 line coverage：{coverage['line_rate']:.1%}。範圍僅限 core 與 validation；不是整套 GUI 軟體 coverage。",'']
    for phase,label in [('confirmation','確認實驗'),('sensitivity','步長敏感度')]:
        if phase in exp:
            state=exp[phase]
            lines += [f"{label}：{state.get('completed',0)} 個完成 checkpoints；批次狀態={state.get('status')}。",'']
    lines += ['## 舊資料重分析','',
        'RT 為 accepted winner 的 threshold crossing 減去背景時間；平均值包括左右選擇。正確率以有效決策為分母，未決策率另列。0% evidence 沒有指定正確方向。','',
        '| γEI / γIE | Evidence (%) | Requested / decided | Accuracy given decision | Mean decision time (ms) | No decision |',
        '|---|---:|---:|---:|---:|---:|']
    for row in result['legacy_behavior']:
        if row['BG_len']!=300 or row['evidence_strength'] not in [0,3.2]:continue
        lines.append(f"| {row['gamma_ei']} / {row['gamma_ie']} | {row['evidence_strength']} | {row['n_requested']} / {row['n_decided']} | {number(row['accuracy_given_decision'])} | {number(row['mean_decision_ms'],1)} | {number(row['no_decision_fraction'])} |")
    lines += ['', '![Archived behavior](derived/legacy_behavior.png)','',
        '歷史 γEI=γIE=1.25 的較高 conditional accuracy，必須與延長 RT、大量未決策一起解釋。舊資料沒有 seed、族群大小或執行版本；不能作為新受控實驗的獨立 seeds，也不能直接與新協定合併。','']
    if alignment:
        lines += ['### 舊版 Figure 9 時間窗查核','',
            f"對 γEE=γEI=γIE=1.25、γII=0、0% evidence 的 archived cohort，{alignment['n_requested']} trials 中只有 {alignment['n_recorded']} 條保存軌跡；其 stored RT 之後最多保存 {alignment['maximum_recording_time_after_stored_rt_ms']:.1f} ms。",'',
            '| 圖中時間窗 (ms) | 真正 RT alignment | 絕對時間 fallback | 對 ±15 Hz 地景有貢獻的 trials |',
            '|---|---:|---:|---:|']
        for row in alignment['windows']:
            lines.append(f"| {row['start_ms']}–{row['end_ms']} | {row.get('decision',0)} | {row.get('absolute_fallback',0)} | {row.get('contributing_trials',0)} |")
        lines += ['', '這是對明確 archived cohort 與 baseline 程式的重播，不代表已確認截圖使用的確切檔案。若 Figure 9 使用這組資料，其 RT-aligned 圖說不成立；曲線仍可作為 absolute-time window comparison，但不能據此聲稱重現 Liu 的時間演化 attractor 機制。新版已移除自動 fallback；完整新軌跡採明確的 stimulus alignment。','']
    lines += [
        '## 模型對應與可比較性','',
        '| 項目 | 原研究 | 本次 DESSiNe 驗證 |',
        '|---|---|---|',
        '| Wang：決策時間 | 30 Hz threshold；另加 250 ms non-decision time | 60 Hz threshold；報告 stimulus-relative decision time，未加 non-decision time |',
        '| Wang：感覺輸入 | Poisson input，偏好／非偏好方向的 coherence slopes 不同 | 對稱改變 constant input amplitude |',
        '| Liu：selectivity | opposite/same synaptic-weight ratios | 僅比對抑制權重比；不匹配全部 conductance、bias、noise 或 gating-state decision threshold |',
        '| 歷史資料 | 未保存執行版本、族群大小與 seeds | 僅對已保存觀測量重新計算，不推定與新模型設定相同 |','',
        '神經元／突觸函式的 AST 與本次原始程式副本一致，紀錄在 model_equation_identity.json。另有一項僅針對目前程式的診斷：原式 NMDA 電壓依賴因子在 v=-0.07 至 -0.05 間約為 0.999719；本次保留原式，不將其視為已確認等同原論文的生物物理 NMDA formulation，也不將此差異認定為任何未重現結果的唯一原因。','',
        '## Numerical reliability','',
        '解析測試包含線性 drift、雙井、積分尺度、實際神經元 Euler 誤差與有限 lag OU。OU 的有限 lag drift 為 `(exp(-kΔ)-1)x/Δ`；不同 lag 的 potential 尺度本來就可能不同。',
        '歷史地景只用 stimulus-to-decision 的可用軌跡。10/20/40 ms lag 與 0.1/0.2/0.4 Hz bins 另列；不跨 unsupported bins 積分。Sampling bootstrap 先抽歷史檔案、再抽 trials；全資料只是有限參考曲線，且子樣本與它重疊，不能當成已知真值或獨立 convergence test。歷史執行版本與未記錄參數的差異不能排除，因此未達采樣精度目標不等於已證明神經元積分發散。','',
        '![Sampling and landscapes](derived/legacy_stability.png)','',
        '50/100/200 requested-trial 子樣本的 95th-percentile NRMSE ≤0.20 是事先指定的實用精度目標，不是普遍的神經科學標準。細節與未通過的設定皆保存在 analysis.json。','',
        *(['輸入離散化另有一項診斷：目前 N=1、E/I rates=1200/2400 Hz；Brian2 的 PoissonInput 使用 Binomial(N, rate×dt)。由此推得每單位時間的 event-count variance 相對理想 Poisson 為 1−rate×dt：dt 由 0.1→0.05 ms，E 的比值為 0.88→0.94，I 為 0.76→0.88。因此整網絡的步長比較同時包含輸入計數變異的改變，不能僅歸因於 Euler 誤差；也未證明這是行為差異的唯一原因。實際物件與套件原始碼雜湊保存在 poisson_discretization.json。[Brian2 2.9.0 原始碼](https://brian2.readthedocs.io/en/2.9.0/_modules/brian2/input/poissoninput.html)。',''] if noise else []),
        '## 新模擬：selective inhibition','',
        '兩組使用相同 500-neuron 方程、dt=0.1 ms、300 ms background、2000 ms constant stimulus、60 Hz threshold。γEI≈0.291、γIE≈−0.163 的組別將 opposite-side / same-side 權重比設為 E→I AMPA/NMDA=0.60、I→E GABA=0.70，並以實際突觸測試核對；此映射不匹配全部模型參數或總 conductance。',
        '決策以每 10 ms 的當下 prefix 及 Brian2 Gaussian kernel 判定；完整模擬後逐 prefix replay，不使用未來樣本來決定較早的 choice。輸入固定到刺激結束，另錄 200 ms；這與歷史 decision-triggered stop 不同。',
        'Pilot seeds 與確認實驗分開。確認實驗只以完成的平衡 rounds 作主要比較；所有已跑 trials 都保留。','',
        f"完成的平衡確認 rounds：{result['confirmation_complete_rounds']}。",'',
        '| Condition | dt (ms) | Evidence (%) | Requested / decided | Accuracy given decision | Mean decision time (ms) | No decision |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for row in result['new_behavior']:
        lines.append(f"| {row['condition']} | {row['dt_ms']} | {row['evidence_strength']} | {row['n_requested']} / {row['n_decided']} | {number(row['accuracy_given_decision'])} | {number(row['mean_decision_ms'],1)} | {number(row['no_decision_fraction'])} |")
    lines += ['']
    behavior_text=[]
    for condition in ['unselective','mapped_selective']:
        cells={r['evidence_strength']:r for r in result['new_behavior'] if r['condition']==condition and r['dt_ms']==.1}
        if 3.2 in cells and 51.2 in cells:
            low,high=cells[3.2],cells[51.2]
            lines.append(f"- {condition} 的描述性結果：3.2%→51.2% evidence，conditional accuracy {number(low['accuracy_given_decision'])}→{number(high['accuracy_given_decision'])}，mean decision time {number(low['mean_decision_ms'],1)}→{number(high['mean_decision_ms'],1)} ms。")
            behavior_text.append(f"{condition}: conditional accuracy {number(low['accuracy_given_decision'])} to {number(high['accuracy_given_decision'])}, mean decision time {number(low['mean_decision_ms'],1)} to {number(high['mean_decision_ms'],1)} ms")
    if behavior_text:lines += ['', '以上為已觀察到的正 evidence 行為趨勢；不等同原模型的定量重現或 selective-inhibition 效率改善。','']
    for condition,metrics in result['new_efficiency'].items():
        lines.append(f"- {condition}: αp={number(metrics['alpha_p'])}%、αRT={number(metrics['alpha_rt_seconds'])} s、η={number(metrics['eta'])}、deadline-adjusted correct decisions/s={number(metrics['deadline_correct_per_second'])}。")
    comparison=result['efficiency_comparison']
    comparison_status=comparison.get('status') or comparison.get('eta_interval_status','unresolved')
    identified=comparison.get('identified_eta_replicates',0);draws=comparison.get('repetitions',0)
    utility_ci=comparison.get('deadline_utility_ratio_ci95')
    if utility_ci and utility_ci[1]<1:
        utility_zh='本次設定下，mapped condition 的 deadline-adjusted utility 較低；沒有重現整體效率改善。'
        utility_en='The mapped condition had lower deadline-adjusted utility in this configuration; overall efficiency improvement was not reproduced.'
    elif utility_ci and utility_ci[0]>1:
        utility_zh='Deadline-adjusted utility 支持改善；整體效率仍須同時滿足 η 的判定。'
        utility_en='Deadline-adjusted utility supported improvement; the joint criterion still requires an identified eta interval above one.'
    else:
        utility_zh='Deadline-adjusted utility 的改善尚未建立。'
        utility_en='Improvement in deadline-adjusted utility was not established.'
    lines += ['',f"η ratio 95% CI：{comparison.get('eta_ratio_ci95')}。",f"Deadline utility ratio 95% CI：{comparison.get('deadline_utility_ratio_ci95')}。",
        f"可識別性／樣本狀態：{comparison_status}；η bootstrap 可識別 draws={identified}/{draws}（0/0 表示未執行 bootstrap）。未識別與樣本不足屬 unresolved，不等於已證明沒有改善。",
        utility_zh,
        f"兩項效率指標是否共同支持改善：{comparison.get('efficiency_improvement_supported',False)}。只有兩項比值的 95% CI 下界都 >1 才使用『效率改善』。",'']
    if result['confirmation_complete_rounds']:
        lines += ['![Held-out behavior](derived/new_behavior.png)','', '![RT distributions](derived/rt_distributions.png)','',
                  '![Full-stimulus zero-evidence landscapes](derived/new_zero_landscapes.png)','',
                  '![Population dynamics](derived/population_dynamics.png)','',
                  '新地景與 population means 包含未決策 trials，與歷史成功決策軌跡的分析分開。曲線只作觀測量與投影動態的描述，不自行宣稱完整 attractor 機制已重現。','']
    temporal=result['temporal']
    lines += [f"時間動態判定：{temporal['status']}；共同且左右成對的 supported bins={temporal['common_symmetric_bins']}。",
        f"早晚 drift 偏向的 difference-in-differences={number(temporal['contrast'])}；95% CI={temporal['contrast_ci95']}。",
        '這是有限 lag projected-drift proxy。即使通過，也不直接證明 Liu reduced-model 的 opposing attractor 消失；端點低值、中央峰高或逐窗曲線不同都不視為穩定 attractor 證據。','']
    if result['confirmation_complete_rounds']:lines += ['![Time-dependent drift](derived/temporal_drift.png)','']
    if result['timestep_comparisons']:
        lines += ['### 時間步長的描述性比較','',
            '| Condition | Evidence (%) | N at 0.1 / 0.05 ms | Timeout difference (fine−coarse) | Mean RT ratio (fine/coarse) | Equivalence status |',
            '|---|---:|---:|---:|---:|---|']
        for step in result['timestep_comparisons']:
            lines.append(f"| {step['condition']} | {step['strength']} | {step['n_coarse']} / {step['n_fine']} | {number(step.get('timeout_difference'))} | {number(step.get('mean_rt_ratio'))} | {step['status']} |")
        lines += ['', '完整 90% intervals 與未變更的 equivalence bounds 見 derived/analysis.json。此樣本分配不能提供足夠的 probability-equivalence 精度。','']
    step_text=[]
    for step in result['timestep_comparisons']:
        if step['strength']!=0. or step.get('mean_rt_ratio') is None:continue
        interval=step.get('mean_rt_ratio_ci90')
        lines += [f"0% evidence 的 {step['condition']}：fine/coarse conditional mean RT ratio={number(step['mean_rt_ratio'])}，90% CI={interval}。",'']
        step_text.append(f"{step['condition']}: ratio {number(step['mean_rt_ratio'])}, 90% interval {interval}")
    if step_text:
        lines += ['步長穩定性也須評估已觀察到的 RT 改變，不能只用樣本不足概括。預設 mean-RT ratio 上界是 1.25；超界結果不支持整網絡對步長不敏感。這些是含未決策選擇效應的 conditional RT 與 stochastic-input discretization 比較，不等於已證明個別神經元的 Euler 積分發散。','']
    lines += ['## 限制與審稿意見的處理','',
        '- 實際測試與解析參考可支持數值計算正確性；它們不能替代神經機制驗證。',
        '- dt=0.05 ms 的網路結果保留實際樣本數。12 小時分配下的 probability equivalence 精度不足，整網絡結果僅為描述性敏感度；預設容差未放寬，也不以 p>0.05 宣稱相同。',
        '- 目前結果不等於 Wang/Liu 原模型的 absolute quantitative reproduction。Wang 本身也是 spiking model；差異需由尺寸、輸入、權重、threshold 與觀測定義逐項解釋。',
        '- BSI/top-down 不在本輪新批次內；目前 Ctr→E 的 feedforward 實作不能當成已驗證 BSI feedback 機制。',
        '- GitHub Actions 只提供設定檔；未實際在遠端執行，不能寫成 CI green。','',
        '來源：[Wang 2013](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0062379)、[Liu 2021 v2](https://www.biorxiv.org/content/10.1101/2021.10.05.463257v2.full)。','',
        '文獻存取限制：Wang primary full text 已查閱；Liu v2 的直接擷取回傳 403，因此核對了 indexed primary excerpts，並補查 v1 author manuscript 全文。這不構成對 v2 全文與數值設定的逐項、版本相同的驗證；來源存取紀錄見 review_sources.json。','',
        '## 重跑','', '先參閱工作目錄 VALIDATION.md。原始資料只需執行一次 audit；analyze/report 可以使用保存資料重跑，不需要重新模擬。']
    import re
    markdown='\n'.join(lines)+'\n'
    markdown=re.sub(r'\]\(derived/([^)]*)\)',lambda m:'](<'+str((output/'derived'/m.group(1)).resolve())+'>)',markdown)
    (output/'REPORT_zh.md').write_text(markdown)
    fine_counts='; '.join(f"{r['condition']} at {r['evidence_strength']}%: n={r['n_requested']}"
        for r in result['new_behavior'] if r['dt_ms']==.05) or 'not yet available'
    qc=f'''# Suggested Quality Control text — evidence-bound draft

We verified the numerical analysis with analytic linear-drift, double-well and finite-lag Ornstein–Uhlenbeck references, explicit decision-time fixtures, metadata/merge tests and seeded Brian2 integration checks. The recorded local suite contains {tests['tests']} tests (status: {tests['status']}). Coverage is reported for the explicitly measured core and validation modules, rather than the entire graphical application. A CI configuration is supplied; remote CI execution has not been verified.

Archived trials were reanalyzed using stimulus-relative decision times from both choice populations, with conditional accuracy and no-decision probability reported separately. Input files were read without modification, and all {len(original_check)} source hashes and modification times were verified after analysis. Landscape sensitivity was assessed across trial counts, state-bin widths and finite drift intervals, with unsupported state bins retained as missing. The full archived estimate is a finite-sample reference, not ground truth; historical seeds and network sizes were not recorded.

The new fixed-stimulus protocol retains complete traces, including no-decision trials, and records parameters, trial seeds, integration step and source identity. Primary confirmation uses prespecified held-out seed batches and complete balanced rounds ({len(result['confirmation_complete_rounds'])} completed rounds, {3*len(result['confirmation_complete_rounds'])} trials per condition and coherence). Efficiency is assessed using the inverse product of the psychometric threshold and mean zero-evidence decision time, together with deadline-adjusted correct-decision output. The latter endpoint charges each timeout at the 2000-ms deadline rather than discarding it. The current joint efficiency-improvement criterion is {comparison.get('efficiency_improvement_supported',False)}; identification/sample status is {comparison_status}, with {identified}/{draws} identifiable eta bootstrap draws (0/0 means bootstrap was not run). The eta-ratio 95% interval is {comparison.get('eta_ratio_ci95')}, and the deadline-utility-ratio 95% interval is {comparison.get('deadline_utility_ratio_ci95')}. Unresolved identification or insufficient replication is not evidence that improvement is absent. Temporal projected-drift status is {temporal['status']}, with {temporal['common_symmetric_bins']} common symmetric bins, contrast {number(temporal['contrast'])} and 95% interval {temporal['contrast_ci95']}.

All {result['total_new_trials']} saved current-protocol simulations include finite-state checks ({result['finite_state_trials']} passed). Completed finer-step counts at 0.05 ms are {fine_counts}; target allocation was 21 per cell, subject to the original shared time budget. They provide descriptive sensitivity; the allocated design cannot establish the prespecified whole-network probability-equivalence precision. The margins were retained. Analytic tests of the implemented Euler neuron and synapse updates separately check error reduction when the step is halved.

Zero-evidence conditional mean-RT fine/coarse comparisons are {'; '.join(step_text) if step_text else 'not yet available'}. The prespecified upper ratio bound is 1.25. Observed step dependence must be reported alongside the limited probability precision; a missing equivalence result is not attributed solely to low power. This comparison does not establish divergence of the individual-neuron Euler update.

{'Input discretization is also relevant: the implemented N=1 PoissonInput is sampled as Binomial(N, rate*dt). For a fixed physical observation duration, expected input count is unchanged, while variance relative to an ideal Poisson count increases from 0.88 to 0.94 for excitatory targets and from 0.76 to 0.88 for inhibitory targets when dt is halved. The network comparison is therefore not an isolated Euler-error test. This diagnostic does not identify a sole cause of behavioral differences. See the [versioned Brian2 source](https://brian2.readthedocs.io/en/2.9.0/_modules/brian2/input/poissoninput.html) and poisson_discretization.json.' if noise else ''}

Observed behavioral endpoints from 3.2% to 51.2% evidence: {'; '.join(behavior_text) if behavior_text else 'confirmation data not yet available'}. These are descriptive configuration-specific trends. {utility_en}

These checks quantify qualitative consistency within the declared DESSiNe configurations. They do not establish numerical identity with the original Wang or Liu models, and unsupported attractor or efficiency claims must remain qualified. Full counts, confidence intervals, failures and analysis settings are available in the accompanying machine-readable evidence.

Reference-access scope is recorded in review_sources.json: Wang primary full text was read; direct access to Liu v2 returned 403, so indexed primary excerpts and the v1 author manuscript were checked. This does not establish version-identical quantitative reproduction of v2.
'''
    (output/'QC_and_reviewer_response_en.md').write_text(qc+'''
## Suggested response to the reviewer

Thank you for distinguishing functional demonstrations from numerical and scientific validation. We have added a reproducible numerical test suite, analytic reference checks, archived-data sensitivity analyses and a seeded confirmation protocol, with executable commands and actual local test outcomes. We also corrected the reporting of stimulus-relative decision times and included both response populations, while explicitly retaining the rate and cost of no-decision trials.

We have narrowed the interpretation of the landscape examples: window-dependent curves alone do not demonstrate monotonically deepening wells or disappearance of an opposing attractor. The accompanying report states which prespecified qualitative signatures are supported, unsupported or unresolved. We do not describe these configuration-specific comparisons as quantitative reproduction of the original models. This remaining limitation, and the fact that the supplied CI job has not yet been executed remotely, are stated explicitly.

For the audited archived cohort, the positive-offset RT windows lacked recorded support and the baseline plotting routine substituted absolute-time windows. We removed this fallback and now report alignment and sampling support explicitly. We also corrected percentage input scaling and included state-bin width in potential integration. These corrections and the regenerated validation outputs should be reflected in the corresponding manuscript captions before submission.
''')
    return evidence
