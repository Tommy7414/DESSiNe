# 三位審稿人修訂與目前結論

更新日期：2026-11-30。下表逐項對照全部 26 個審稿主題群組。下表的「已支援」表示相應文字、功能或指定範圍的證據已具備；「部分完成」表示仍有未完成的科學驗證、資料來源或平台限制；「待補／延後」表示尚未實作或發布。這些狀態不等同審稿人已接受，也不把本地測試通過視為完整模型重現。

正式稿件目標為原專案的 `paper/main.tex`／`main.pdf`；[論文整合稿][paper]保留作者目前的摘要、Introduction、作者與機構、族群／執行時間說明及既有引用。`jors_template.tex`／PDF 保留原始空白模板。11 張採用圖片與使用者提供的 PNG 逐位元一致；[稿件檢查記錄][paper-checks]包含編譯、圖說、資料與版面核對。作者的審稿回覆與原文保留證據另存於本機，不隨公開來源發佈。

## Reviewer 1：11 個主題

| ID／主題 | 已完成修改與證據 | 目前狀態與界線 |
| --- | --- | --- |
| R1-title／標題 | 採用含 Simulation and Visualization 的作者修訂標題。[稿件][paper] | 已支援。 |
| R1-abstract／摘要與工作流程 | 保留作者新版獨立摘要，修正不完整句子；交代 Brian2、PyQt5、DM 單次監看及 EL 批次／分析角色。[稿件][paper] | 已支援；沒有在摘要加入未確認的數值成效。 |
| R1-keywords／關鍵字 | 納入 Perceptual Decision-Making、Psychometric Function、Brian2、Speed–Accuracy Tradeoff 等修訂詞。[稿件][paper] | 已支援。 |
| R1-introduction／概念與模型脈絡 | 依作者新版段落說明兩選項決策、attractor／energy landscape、BSI／selective inhibition、工具差異與軟體定位；明示 Liu 2021 為 preprint。[稿件][paper] | 已支援；工具比較以文字呈現，未新增全面比較表或 spiking 優越性證據。 |
| R1-architecture／Methods、架構、族群與成本 | Figure 2 納入模型／Brian2／GUI 層；定義 U(x,t)、預設 E60／I50 每側及 NSE280、10-ms 增量監看，保留作者硬體／耗時觀察；刪除通用 1,000-trial 穩定保證。[稿件][paper]、[模型來源稽核][model] | 部分完成；耗時是特定條件觀察，非標準效能測試；係數校準／歷史來源仍待作者確認。 |
| R1-qc／QC、科學 benchmark、收斂與測試 | 四項 functional checks 留在 Quality control；加入解析參考、資料／決策／alignment 測試，並分開報告 qualitative、sampling、dt 與 published quantitative comparison。[QC 補充][qc]、[GUI 回放][gui]、[測試程式][tests] | 部分完成；部分定性趨勢有支持，整網 dt 等價與完整原模型定量重現未成立，BSI 行為未驗證。 |
| R1-reuse／研究、教學、外部分析與擴展 | 補上研究工作流程、headless batch、CSV／array 讀取及 GABA decay 原始碼修改例。[教程][tutorial]、[API][api]、[batch 範例][batch] | 部分完成；DDM、EEG／MEG、Bayesian 整合、教學成效及大網路 scaling benchmark 未實作／驗證。 |
| R1-figure2／Figure 2 | 新架構圖直接列 Wang／Liu／Brian2，DM 指向 Figure 7、EL 指向 Figures 8–11。[稿件][paper]、[圖件稽核][figure-audit] | 已支援。 |
| R1-usability／教程、API、metadata 與回歸測試 | README 連結完整操作教程、API、十欄 trial record／schema／相容性規則及可執行範例；新增相關回歸測試。[教程][tutorial]、[API][api]、[資料格式][format]、[測試程式][tests] | 已支援目前流程；完整最終套件測試與 coverage 數值見文末同一凍結版本實測，不能當作完整 GUI／跨平台涵蓋。 |
| R1-output／示範輸出 | 提供小型已識別數值、重新繪圖腳本及 Figures 8–11 的實際輸出；預設重繪不重跑模擬。[publication 範例][publication]、[執行記錄][publication-run] | 已支援；重繪既有估計值不等於重新估計原始 trajectory 的 drift。 |
| R1-online-docs／編譯及線上文件 | 安裝、教程、API、schema 與範例已有可互連的 repository Markdown。[README][readme]、[API][api] | 待補；尚未發布 ReadTheDocs 等編譯式線上文件站。 |

## Reviewer 2：7 個主題

| ID／主題 | 已完成修改與證據 | 目前狀態與界線 |
| --- | --- | --- |
| R2-qc／自動測試及各圖來源 | 建立 numerical／I/O／metadata／GUI adapter 測試；目前 Figure 7 為 DM-DEMO，Figures 8–11 為具檔案 hash、設定及數值輸出的 ARCH 系列再分析。[測試程式][tests]、[現行圖件 manifest][manifest]、[GUI 回放][gui] | 部分完成；新的採用圖可追溯，舊截圖的 generating runs 及部分歷史設定仍未知；不可用新圖回填舊圖來源。 |
| R2-reuse／可安裝套件、匯出及延伸 | 建立標準 wheel 安裝路徑、code-only／選擇性 LFS 下載說明，文件化 CSV 與 firing-rate array 匯出。[README][readme]、[API][api]、[資料格式][format]、[既有隔離安裝記錄][wheel] | 部分完成；本次最終來源的全新隔離安裝已通過；未發布 PyPI，也未加入通用模型 plugin。 |
| R2-figures／標示、單位、事件與圖說 | Figure 1 區分 NSE、Poisson 與 Ctr 投射；Figure 7 加入 model units／軸／400-ms onset、676.3-ms readout、690-ms input-off；Figures 8–11 寫出具體條件、counts、lag／bins／origin；Figure 11 含 0% 與正確統計定義。[圖說][captions]、[圖件稽核][figure-audit]、[manifest][manifest] | 已支援新的採用圖；未把投影曲線直接當作 attractor 穩定性證明，也未把 readout 與 input-off 混為一事。 |
| R2-docs／API 與 reuse 文件 | 補齊核心呼叫、參數／回傳／單位、模型修改例、metadata 合併規則及 legacy 限制。[API][api]、[資料格式][format] | 已支援；超出目前接口的模型修改仍需讀取／修改原始碼。 |
| R2-samples／資料說明及重複資料 | 提供小型 figure-data、source manifest、trial CSV 與讀取定義；分析排除完全相同的重複檔，保留原資料。[manifest][manifest]、[資料格式][format]、[publication 範例][publication] | 部分完成；未刪除原始 archive；不同檔案是否獨立實驗仍不能由檔名／metadata 一致直接推定。 |
| R2-summary／可重用路徑、彈性與 spiking 理由 | 採套件＋文件化程式接口／原始碼修改的 reuse 路徑；說明神經元 spike／synapse 層級可觀察性。[API][api]、[研究範圍草稿][rationale] | 部分完成；任意 metadata 分組、任意 evidence levels、合併應用及匹配的 spiking-vs-rate benchmark 延後；未聲稱 rate model 不足。 |
| R2-minor／術語、Linux、繪圖、封裝及效能 | 修正 GABA 下標、U(x,t)、抑制性投影 API、引用與 landscape／behavior 分組；GUI 顯式提供 origin、bins、support、lag、pre-decision；統一雙面板行為圖、移除 display fit。[稿件][paper]、[GUI 回放][gui]、[Linux 指引][linux]、[部署文件][deployment] | 部分完成；Linux 互動桌面未驗證；本次 Ubuntu offscreen／headless CI 已通過118項；雙 app、Start 介面、NeuronGroup／Synapses 合併與效能重構延後，live 尾端 smoothing 下降不作生物解釋。 |

## Reviewer 3：8 個主題

| ID／主題 | 已完成修改與證據 | 目前狀態與界線 |
| --- | --- | --- |
| R3-workflow／Figure 2 輸入輸出 | 架構圖及 caption 清楚連結 DM／EL 與後續輸出圖、操作流程。[稿件][paper]、[圖件稽核][figure-audit] | 已支援。 |
| R3-tests／unit tests 與 coverage | 已建立自動測試、JUnit／coverage 及 source guard 產物流程；含有限 GUI adapter／實際 Brian2 檢查。[測試程式][tests]、[QC runner][qc-runner]、[CI 設定][ci] | 已支援本地驗證流程；最終精確結果見文末。CI 設定存在不等於遠端 numerical CI 已通過。 |
| R3-reuse／worked examples | 提供設定→batch→PKL reload→CSV／plots 的範例、GABA decay 修改例及可快速重繪的出版圖範例。[batch 範例][batch]、[API][api]、[publication 範例][publication] | 已支援；小型示例驗證操作，不保證某個科學效應或教學成效。 |
| R3-screenshots／緊湊可讀截圖 | 採用使用者指定的最新版 Figures 3–6；最終整合 PDF 的 11 張圖與頁面已檢查，PNG 本身未再修改。[稿件檢查記錄][paper-checks]、[圖件稽核][figure-audit] | 已支援；舊 GUI 截圖不被當作新增 analysis controls 的畫面證據。 |
| R3-usability／交叉引用與使用便利性 | README、教程、API、schema、範例與 DM／EL 圖件互相連結；支援流程與問題回報資料有明確說明。[README][readme]、[教程][tutorial]、[API][api] | 已支援目前 task-specific 流程；一般化應用需求另列為延後工作。 |
| R3-install／macOS damaged app 與 PyQt5 devcontainer | 封存檔稽核及受控 ZIP／ditto 對照高度支持 Qt framework symlink 遺失造成封裝損壞；加入 build／簽章／解壓回測流程與 Linux wheel／Qt 指引。[部署文件][deployment]、[macOS 證據][macos]、[Linux 證據][linux-evidence] | 部分完成；尚未重現審稿人的完整故障鏈。Developer ID、notarization、保留 quarantine 的全新下載／Finder 驗證及 Linux 互動桌面／原始 devcontainer 故障重現仍待補。 |
| R3-support-model／求助、conductance、引用及例子 | README 與 issue template 列出回報欄位；以既有 key 修復作者佔位引用；列出實際 dimensionless coefficients、NMDA／BSI 表示與已知／未知來源。[README][readme]、[issue template][issue]、[模型來源稽核][model]、[稿件][paper] | 部分完成；物理單位換算、部分係數來歷、0.3 normalization 的移植及 nominal S／R 校準仍待作者確認。 |
| R3-typos／四處文字問題 | 新 Figure 6 caption 取代含 Those file are 的舊句；改為 Advanced programmatic use；補函式清單空格；採 Extending the model。[稿件][paper] | 已支援；四項均有實際修正／改寫。 |

## 科學結果應如何表述

- **定性一致：**獨立 360-trial confirmation 在兩組 connectivity、六個 evidence levels、每格 30 trials 下，對較強正 evidence 呈現 conditional accuracy 上升、decision time 通常下降。這是指定配置的描述性結果；不是對 Wang／Liu 原始數值的完整重現，也不與出版圖的 archived cohorts 混合。[QC 補充][qc]
- **Sampling：**既有 bootstrap gate 為至少 80% replicates 可用且 q95 NRMSE ≤0.20，參考是有限且重疊的 full-cohort 曲線。部分配置達標、部分未達標，不能推出固定 100、200 或 1,000 trials 普遍足夠；state coverage 與有效 replicate 比例必須一起看。[Sampling 記錄][sampling]
- **Timestep：**整網路步長減半時，0% evidence 的 conditional mean RT 在兩組配置約增加 29%／35%，等價未成立。固定事件單一 seed probe 的兩組 RT 約增加 1.0%／31.5%；它既不能證明 convergence，也不能把差異完全歸因於 PoissonInput。改變 dt 同時改變固定物理期間的輸入 count variance。[QC 補充][qc]、[fixed-event 記錄][fixed]
- **機制及 replication：**測試 mapping 未重現 selective inhibition 的整體效率優勢；opposing-attractor disappearance 因 common-state support 不足仍未解決。未做完整 published performance／RT distribution／landscape 定量對照；解析測試、參數敏感性與圖件重繪各自回答不同問題。[QC 補充][qc]
- **BSI／模型表示：**沒有合格的已識別 BSI cohort 可支持行為 benchmark。S／R 是 nominal controls，control coefficient 同時進入 presynaptic increment 與 current；目前 dimensionless NMDA expression 與引用文獻所印公式不等價。物理校準與目標方程待作者確認，本次沒有改動神經元／突觸方程。[模型來源稽核][model]、[BSI 資料稽核][bsi]

## 現行圖件與實測界線

Figure 7 是具 seed／monitor record 的新 DM 示範。Figure 8 使用 422／700 recorded／requested trajectories；Figure 9 為同 cohort 的 **B40、六個 simulation-start 200-ms windows**，每窗都有 422 條 trajectory 提供部分合法 sample pairs，但 supported state domains 不同。Figure 10 使用 0.4-Hz bins，三組 recorded／requested 為 520／550、199／200、422／700；Figure 8 的 bins 為 0.1 Hz。Figure 11 是兩組、六個 strengths 的 conditional right-choice probability＋nominal Wilson 95% intervals，以及**兩種完成選擇皆納入、扣除 background**的 mean decision time＋population SD；timeout 與 denominators 另外保留。[manifest][manifest]、[圖說][captions]

新的 GUI 回放已用實際載入路徑核對單／雙組行為統計與 archive summary，也核對 full-scale、六個 time windows 及 coarse bins；回放期間來源 hash 保持一致。這些是 **offscreen Qt＋既有資料／受控 fixture**，不等於新跑隨機模擬、打包 app 的 native smoke test 或完整使用者操作驗證。[GUI 回放][gui]

新圖的來源可追溯，不代表舊截圖來源已找回。歷史 population sizes、seed、integration step、生成版本、smoothing width 及超出完全重複排除的獨立性仍有缺漏；[舊圖來源記錄][historical]維持獨立，不以目前預設值補填。

## 本地建置、遠端 CI 與發布

Wheel 安裝、程式／asset 封裝一致性、app 原生視窗、deep signature、archive round trip 是分開的檢查。已提供本地 build 與驗證流程及較早版本的實際紀錄；本次最終凍結來源的精確 test／coverage／wheel／app 結果由整合程序在下方補記，不能沿用較早測試數量或舊 app 的成功作為最新證明。[部署文件][deployment]

本次確切來源提交2b0c9f06已通過遠端 Numerical QC（118項，零失敗）及macOS兩App建置／簽章／封存回測；來源與結果記錄在final_verification.json。本地及CI的ad-hoc簽章通過不等於Developer ID、Apple notarization或下載後Gatekeeper／Finder通過。Ubuntu offscreen／headless測試已通過；互動Linux桌面及原始devcontainer故障仍未重現。[CI 設定][ci]、[macOS 證據][macos]、[Linux 證據][linux-evidence]

## 最終 1.2.4 實測結果

- 原專案完整測試 **118 passed，0 failures／errors／skips**；133.43秒，40個Python輸入檔在測試期間未變動。
- Core＋validation coverage為1,440／2,254行（63.89%）、297／646 branches（45.98%），不代表完整GUI coverage。
- DM軸／事件／九面板、螢幕捲動、手動Reset與重入防護已補齊。EL載入／新批次地景與live activity路徑皆有直接測試；controlled live-method回放不當作新增科學模擬。
- 全新隔離venv的1.2.4 wheel正常安裝、25個runtime檔案及28個imports通過，pip check通過。
- 兩個macOS arm64 App均通過來源比對、deep signature、ditto ZIP round trip與原生視窗啟動；目前直接位於dist/，舊App封存在dist/archive/。仍為ad-hoc版本，未完成Apple notarization。
- 正式論文26頁／11圖；raw PKL保留。442個科學scalar records重新核對16個behavior cells；完整raw rate trajectories未在compact版本重複分發。

完整來源及結果見[final_verification.json](final_verification.json)。[固定審稿tag的遠端CI](https://github.com/Tommy7414/DESSiNe/actions/workflows/numerical-tests.yml?query=branch%3Areviewer-v1.2.4-r2)已對同一來源通過；CI設定或本地通過本身仍不等於遠端成功，實際run連結見final_verification.json。私密審稿回覆另附於上繳套件，不隨公開Git來源上傳。

[paper]: <../paper/main.tex>
[paper-checks]: <../validation/reviewer-final/paper/final-checks.json>
[readme]: <../README.md>
[tutorial]: <../docs/tutorial.md>
[api]: <../docs/api.md>
[format]: <../docs/data_format.md>
[captions]: <../docs/captions.md>
[figure-audit]: <../docs/figure_audit.md>
[historical]: <../docs/figure_data_mapping.md>
[manifest]: <../paper/figure_data_manifest.json>
[model]: <../docs/model_provenance.md>
[rationale]: <../docs/scientific_rationale_draft.md>
[qc]: <../validation/2026-11-30/minimum_qc/SUPPLEMENT.md>
[sampling]: <../validation/2026-11-30/minimum_qc/SAMPLING.md>
[fixed]: <../validation/2026-11-30/minimum_qc/fixed_event_summary.json>
[bsi]: <../validation/2026-11-30/minimum_qc/bsi_availability.json>
[gui]: <../validation/reviewer-final/gui/EL/gui_routes.json>
[tests]: <../tests>
[qc-runner]: <../scripts/run_qc_tests.py>
[ci]: <../.github/workflows/numerical-tests.yml>
[batch]: <../examples/batch_simulation.py>
[publication]: <../examples/publication_figures.py>
[publication-run]: <../validation/reviewer-final/publication/generation.json>
[wheel]: <../validation/reviewer-final/wheel/summary.json>
[deployment]: <../docs/deployment.md>
[macos]: <../validation/2026-11-30/reviewer23/macos/README.md>
[linux]: <../docs/linux_install.md>
[linux-evidence]: <../validation/2026-11-30/reviewer23/linux/README.md>
[issue]: <../.github/ISSUE_TEMPLATE/bug_report.yml>
