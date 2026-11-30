# 檔案用途與審稿交付入口

這份清單區分實際程式、文件、可重製資料及驗證紀錄。執行獨立 App 需要保留完整 `.app` 套件；開發與重製研究結果則使用以下來源檔案。App、ZIP、快取與建置目錄不直接放進 Git。

## 目前入口

| 位置 | 用途 |
|---|---|
| `dist/DESSiNe_DMApp.app` | 本機建置的 DM；視窗標題顯示 1.2.4。 |
| `dist/DESSiNe_ELApp.app` | 本機建置的 EL；視窗標題顯示 1.2.4。 |
| `dist/releases/1.2.4/` | 兩個 App 的 ZIP 與校驗碼。 |
| `dist/archive/` | 保留的舊 App／舊建置，供追溯；不是目前入口。 |
| `paper/main.tex`／`main.pdf` | 正式稿來源與編譯稿。 |
| `docs/reviewer_revision_summary.md` | 三位審稿人 26 個主題的修改／證據／限制。 |
| `docs/final_verification.json` | 本次來源、測試、建置及資料一致性的機器可讀結果。 |

`dist/` 是建置產物：單純 clone 原始碼時不會自動包含 App。依 `docs/deployment.md` 建置或使用另行提供的本次審稿 App ZIP。舊 v1.2.3 release 與本次修訂有別。

## 根目錄及自動化

| 檔案／資料夾 | 用途 |
|---|---|
| `README.md` | 安裝、操作與文件入口。 |
| `VALIDATION.md` | 科學驗證範圍、數值敏感性及未通過項目。 |
| `pyproject.toml` | 套件名稱、版本、Python 及相依套件設定。 |
| `setup.cfg` | 原有 `src` 套件搜尋設定。 |
| `requirements.txt` | 執行程式需要的固定版本；包括 SciPy。 |
| `requirements-validation.txt` | pytest／coverage 等測試工具。 |
| `pytest.ini` | 測試搜尋位置及 simulation marker。 |
| `.gitignore` | 排除快取、建置與 App 產物。 |
| `.gitattributes` | 原有大型 PKL 的 Git LFS 設定。 |
| `.github/workflows/build.yml` | 原有多平台 release 流程，保留其觸發條件並修正 macOS 封存。 |
| `.github/workflows/numerical-tests.yml` | 遠端自動測試與 coverage 產物。 |
| `.github/workflows/macos-bundle-check.yml` | 額外建置與驗證 macOS App。 |
| `.github/ISSUE_TEMPLATE/bug_report.yml` | 問題回報欄位。 |
| `data/` | 原始 PKL archive，與新增的小型 figure data 分開。 |
| `LICENSE` | 原有授權。 |
| `fix_meta_strength.py`／`tempCodeRunnerFile.py` | 原有修補工具／編輯器暫存，非目前正式操作入口。 |

## docs：每份文件

| 檔案 | 用途／目前性質 |
|---|---|
| `tutorial.md` | DM→EL、批次與資料再分析教程。 |
| `api.md` | Python 介面、參數、回傳值與模型修改例。 |
| `data_format.md` | PKL schema、trial record、單位、時間及相容性。 |
| `deployment.md` | PyInstaller、ZIP 保留 symlink、簽章與發布驗證。 |
| `linux_install.md` | Linux／PyQt5 指引，保留未完成 runtime 驗證的限制。 |
| `captions.md` | 採用圖片的 LaTeX captions。 |
| `figure_audit.md` | 目前圖片的設定、來源及重製方法。 |
| `current_figure_data_mapping.json` | 目前圖片的來源 hash、數據與設定。 |
| `figure7_replacement.md` | 新 DM 示範圖的記錄條件。 |
| `figure_audit_historical.md` | 歷史截圖稽核。 |
| `figure_data_mapping.md`／`.json` | 舊截圖的來源缺漏；不是目前圖片 manifest。部分測試仍核對這項區分。 |
| `model_provenance.md` | 參數來源、normalized coefficients 與未確認的物理校準。 |
| `scientific_rationale_draft.md` | 早期 spiking rationale 草稿；正式稿已納入有界線的範圍說明。 |
| `manuscript_reviewer2.patch`／`manuscript_reviewer23.patch` | 歷史修訂補丁；目前主稿不應再次直接套用。 |
| `reviewer_revision_summary.md` | 全部審稿主題對照。 |
| `final_verification.json` | 最新實測結果；歷史測試數量另行留存。 |
| `files_guide.md` | 本清單。 |

## 實際程式

| 模組 | 用途 |
|---|---|
| `apps/DESSiNe_DM.py` | 實際 DM GUI、模擬流程及即時圖。 |
| `apps/DESSiNe_EL.py` | 實際 EL GUI、載入／批次／地景與行為分析。 |
| `core/network_set.py` | 神經網路及原有 neuronal／synaptic equations。 |
| `core/functions.py` | 批次、讀寫、共享地景與行為分析／繪圖。 |
| `core/plot_func.py` | DM 最終九面板圖的座標、legends 與事件標記。 |
| `core/data_generator.py` | 不開 GUI 的批次入口。 |
| `core/validation_analysis.py` | 共享 decision、RT、drift／potential 及 metadata 規則；屬實際分析功能。 |
| `validation/data_io.py` | 舊資料轉換、NPZ、metadata 與 source identity；GUI／core 也使用其中函式。 |
| `validation/__main__.py` | audit／simulate／analyze／report CLI，預設從當前目錄的 data 讀取。 |
| `validation/audit.py` | archive inventory 及原始資料完整性稽核。 |
| `validation/alignment_audit.py` | 診斷舊版 alignment／fallback；正式繪圖不採用該 fallback。 |
| `validation/simulation.py` | 共享原方程的固定刺激驗證 wrapper，與 GUI protocol 分開。 |
| `validation/experiment.py` | seed、排程、續跑及時間上限。 |
| `validation/report.py` | 統計、bootstrap、sampling／dt 及效率比較。 |
| `validation/report_documents.py` | 由紀錄產生報告及檢查測試 source hashes。 |
| `__init__.py` 等 | 套件標記；最上層也定義目前版本。 |

上表皆位於 `src/dessine/`。其中 `src/dessine/validation/` 是程式；最外層 `validation/` 是證據。二者用途不同。

## scripts 及 PyInstaller

| 檔案 | 用途 |
|---|---|
| `scripts/run_qc_tests.py` | 全套測試、JUnit、coverage、測前後 source hashes。 |
| `scripts/build_macos_apps.py` | 建置兩個 App、驗簽、封存及解壓回測。 |
| `scripts/verify_frozen_source.py` | 比較 App 內 project bytecode／assets 與指定來源。 |
| `scripts/verify_negative_controls.py` | 在隔離副本植入已知錯誤，確認測試能拒絕它們。 |
| `pyinstaller/DESSiNe_DMApp.spec` | DM 建置規格。 |
| `pyinstaller/DESSiNe_ELApp.spec` | EL 建置規格。 |
| `pyinstaller/requirements-build.txt` | 固定 builder 版本。 |
| `pyinstaller/official-release-workflow.patch` | 原有官方 workflow 的補丁留存；目前 workflow 已整合。 |

## tests：逐檔測試範圍

| 檔案 | 範圍 |
|---|---|
| `test_cli.py` | archive→analysis→report CLI。 |
| `test_csv_and_figure_mapping.py` | CSV 時間、choices、timeouts 及歷史圖來源。 |
| `test_experiment.py` | seed、排程、期限、worker 及續跑。 |
| `test_gui_analysis_controls.py` | 實際 EL 控制、單／多組、live 路徑、單位及版本。 |
| `test_dm_annotations.py` | 實際 DM 刷新／九面板、標記與單位。 |
| `test_legacy_alignment.py` | 舊版 alignment 診斷。 |
| `test_missing_summaries.py` | undefined choice／RT 及 no-decision 分支。 |
| `test_numerical_analysis.py` | 解析參考、drift／potential、尺度、support、lag 及 grouping。 |
| `test_pipeline_io.py` | 原始資料 guard、NPZ 與 metadata。 |
| `test_production_adapters.py` | 共享 production 接口、兩種 choices RT 及小型實際 batch。 |
| `test_publication_example.py` | 小型 figure data 快速重繪。 |
| `test_reuse_workflow.py` | 範例、schema 及合併相容性。 |
| `test_scientific_reporting.py` | uncertainty、source identity、效率及科學限制。 |
| `test_simulation.py` | seeded 小模型及單一神經元數值檢查。 |

## paper／examples 中的小型數值檔

`paper/figures/` 為作者指定的 11 張圖片；原圖檔名沿用，因此 `Fig1_DESSiNe_EL.png` 到 `Fig5_DESSiNe_EL.png` 分別對應正式稿 Figures 7–11。

| 檔案／模式 | 用途 |
|---|---|
| `paper/captions.json` | 圖說結構化匯出。 |
| `paper/figure_data_manifest.json` | 目前正式稿圖件 manifest。 |
| `paper/vancouver.bst` | 現稿使用的本地 bibliography style。 |
| `paper/jors_template.*`／`main_copy_1213.tex` | 保留的原模板／替代稿。 |
| `paper/provenance/` | 較早的 manifest、API probe、redraw 與 Figure 7 run 記錄。 |
| `behavior.csv` | 各條件 choice／RT／trial counts。 |
| `decisions.csv` | 逐 trial 決策。 |
| `figure7_monitors.npz` | DM 示範監測資料。 |
| `landscape_gamma*.csv/.npz` | 三組 0.1-Hz bins 估計；Figure 8 使用其中 selective cohort。 |
| `landscape_bin0.4_gamma*.csv/.npz` | Figure 10 的三組 0.4-Hz bins 估計。 |
| `window_<start>_<end>.csv/.npz` | 較早 B15 時窗估計。 |
| `window_B40_<start>_<end>.npz` | 目前 Figure 9 的六個 B40 時窗估計。 |
| `examples/batch_simulation.py` | 新跑小型示範 batch、PKL、CSV 及圖片。 |
| `examples/recompute_validation_scalars.py` | 由公開 scalar CSV 重新核對16個 behavior cells，不重跑模擬。 |
| `examples/publication_figures.py` | Figures 8–11 快速重繪，或指定 raw PKL 再分析。 |
| `examples/figure_data/` | 供快速重繪使用的資料副本；DM monitor 有相同內容的命名副本。 |

數值檔主要位於 `paper/data/` 與 `examples/figure_data/`。保留兩份讓稿件附件與獨立範例各自可用；它們不是新增的獨立 trials。

## 證據及可再產生的檔案

`validation/reviewer-final/` 保存目前交付的 source-bound tests、實際 GUI 路徑、App、paper、wheel 與 scientific scalar evidence。`science/confirmation_trials.csv` 為 360 筆 confirmation；`timestep_trials.csv` 為 82 筆 fine-step 診斷，16 個 behavior cells 已由這些 scalar records 重新核對。未在此重複分發所有 rate trajectories；分析範圍與 hashes 寫在 manifest。

日期資料夾保留各輪科學研究及工程稽核，不能只因檔名含 current 就認為它是最新程式的測試。歷史 GUI／build／test 紀錄與目前 source identity 必須區分。

`.coverage`、`.pytest_cache/`、`__pycache__/`、`.DS_Store`、`build/` 和 `paper/build/` 是自動產物／快取。`.app` 內的 Python、Qt、Brian2 及 NumPy／SciPy libraries 是完整套件的一部分；不要把套件內部當作上述研究證據目錄。

## Version 1.2.4 public distribution

`docs/release_1.2.4.md` records the public download location, actual evidence and incomplete platform/signing checks. `.zenodo.json` supplies machine-readable software metadata to the existing Zenodo release integration; it preserves the prior public creator name and does not reuse an old DOI. Neither file is runtime code.
