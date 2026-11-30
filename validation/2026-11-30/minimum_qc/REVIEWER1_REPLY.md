# 第一審稿人：最小可用回覆

這是回覆與替換文字包，不是「所有模型驗證皆已通過」的聲明。原始論文檔及模型公式未被更改。

最短可貼用版本見 `REVIEWER1_REPLY_SHORT.txt`。最後一輪本機測試87項通過，0 failures/errors/skips，測試期間source hashes一致。Coverage限core與validation：line 59.86%、branch 41.4%；不是整套GUI coverage。原始85個PKL最後核對hash與mtime皆一致。

## 核對後的結論

- 審稿人明確要求：自動化測試、數值可靠度、文獻比較、實作限制，以及 QC 與 Example Usage 的分工。審稿人沒有指定必須新增 BSI 實驗，也沒有指定必須做固定事件實驗；這兩項是後續診斷／補強建議。
- 現有證據足以補上自動化測試、cohort-specific sampling sensitivity、基本 evidence-dependent 行為，以及透明的失敗／未確認項目。它不足以宣稱完整重現 Wang/Liu 的定量結果。
- 不能把「程式不同」作為數值差異的充分解釋。尤其 dt 敏感度、NMDA 表示方式與 BSI 權重映射須揭露；不能用基本行為趨勢取代這些檢驗。
- 最小修改：插入 `QC_REPLACEMENT.tex` 與定性 benchmark 表，修正 estimator 方法式，將 Example Usage 保留為操作流程，收斂不受支持的機制與 convergence 宣稱。以下英文的「revised text」指本包提供的替換文字；提交前須實際納入稿件。

## English response to the QC comment

Thank you for distinguishing functional demonstrations from numerical and scientific validation. We agree that the original QC section was insufficient. The revised QC text separates four functional checks from the usage instructions and adds executable automated verification, numerical reference checks, and a supplementary qualitative model benchmark. Example Usage is restricted to the worked workflow; it is not presented as validation evidence.

The local automated suite passed 87 tests and checks analytic drift/potential references, decision-time origin, both choice populations, no-decision handling, metadata compatibility, trajectory alignment, and short actual Brian2 simulations. Its execution record, JUnit results, coverage scope, and tested-source hashes are supplied. A Numerical QC workflow is included, but we do not claim a successful remote numerical test run: the public runs we inspected were PyInstaller build/release jobs, not this test suite.

We quantified sampling sensitivity using the existing archived cohorts, rather than asserting a universal minimum of 1,000 trials. At the existing practical precision criterion, the archived EI=IE=1.25 cohort met the criterion at requested bootstrap sample sizes of 100 and 200 trials (95th-percentile NRMSE 0.082 and 0.057; 190/200 and 200/200 usable bootstrap replicates). The unselective cohort did not meet it at 200 trials (0.687). Resampling was hierarchical, with replacement, first across files and then trials. These errors are relative to a finite, overlapping full-cohort reference, not ground truth. Bin width, drift lag, supported state range, and failed settings are reported separately.

The held-out confirmation comprises 360 trials, with 30 per condition and evidence level. Both configurations showed increasing conditional accuracy and decreasing mean decision time over positive evidence strengths. However, selective-inhibition efficiency improvement was not reproduced in the tested configuration, and the proposed time-dependent attractor interpretation remained unresolved because common-state support was insufficient. The benchmark table makes these distinctions explicit.

We also disclose material timestep sensitivity. Halving dt from 0.1 to 0.05 ms increased zero-evidence conditional mean decision time by approximately 29% and 35% in the two configurations. Accordingly, we do not claim whole-network numerical convergence. The Poisson-input discretization and the NMDA equation/voltage convention are documented as additional numerical limitations, without attributing all differences to one cause or silently changing the model. BSI behavioral modulation and the feedback mechanism are not described as validated.

These additions provide quantitative evidence for specified numerical components and configuration-specific qualitative behavior. They do not establish full quantitative replication of the original publications. We have narrowed the corresponding claims rather than treating model differences as a substitute for validation.

## 其他第一審意見：最短補充回覆

**Implementation/architecture.** The proposed text supplied with the review material states the 500-neuron default population sizes, Brian2 core and GUI layers, 10-ms incremental monitoring, and computational constraints. Recorded fixed-stimulus validation jobs had median wall times of approximately 146 s at dt=0.1 ms and 315 s at dt=0.05 ms with two concurrent workers; these are protocol-specific observations, not standardized GUI benchmarks. The current author TeX no longer contains the flagged `(author?)` placeholder. The final figure and placement of the landscape definition still require manuscript-level checking; this package does not claim those external edits have been applied.

**Reuse/documentation.** The workspace includes `docs/tutorial.md`, `docs/api.md`, `docs/data_format.md`, and `examples/batch_simulation.py`. These provide a worked workflow, callable entry points, data-format conventions, and an executable example. Statements about published documentation, downloadable revised sample outputs, or remote CI require publication of this revision; local files alone do not establish those public claims.

**Figures.** Historical image assets are identified, but exact numerical sources remain author-pending. The revised captions must not assert progressive well deepening or RT alignment from the images alone. The supplied validation figures have identified data and explicit metric definitions; they are new validation outputs, not proof of the historical figures' exact provenance.

## 使用前需完成的最小清單

1. 把 `QC_REPLACEMENT.tex` 放進 QC；Example Usage 只留操作步驟與 tutorial。
2. 用 `METHOD_ESTIMATOR_REPLACEMENT.tex` 修正舊的 drift/integration/alignment 敘述；將 `NETWORK_SCOPE_INSERT.tex` 接在 S/R 定義後，避免把 nominal controls 寫成已校準的電流比。採用 `FIGURE9_11_NOTES.md` 的圖說界線。
3. 附上 `SUPPLEMENT.md`、`SAMPLING.md`、測試記錄及新 validation 圖。不要寫 BSI、feedback、numerical convergence 或全部原文結果已重現。
4. 若要寫「remote Numerical QC passed」，先把同一版 source/workflow 發布並取得該 commit 的成功 run URL；目前不能使用歷史 binary build 的成功紀錄代替。

固定事件小診斷已完成四次：unselective RT 466.6→471.4 ms；mapped-selective 477.0→627.05 ms。兩種步長使用完全相同的外部輸入，四次狀態皆finite、choice方向一致。這只有一個seed，不能外推population差異；尤其mapped仍有31.5%的單次RT差異，不會改變本回覆的 convergence／模型重現判定。結果見 `fixed_event_summary.json`。
