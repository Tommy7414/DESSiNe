# DESSiNe Reviewer 2 / 3 最終修訂報告

日期：2026-11-30。此報告區分已完成的本機工程／排版工作與仍需作者的科學、平台和發行證據。沿用既有 schema 2、API、tutorial、CSV、test suite 與 CI；沒有重構模型或變更 decision/RT 定義、protocol、population sizes、synaptic weights、estimator 或 PKL schema。

**最新完整測試為 87 passed，84.53 秒，exit 0。** 這是最後整合版本的新執行，不是沿用先前 79 passed。完整測試、coverage、最新 wheel 和兩個 app 的 embedded-source binding 都對應同一份 52-input manifest：

`cc144e93df22659b05c28a2b7d4ded6141540d921e48293236ff4056ff3c1dd8`

來源：`integrated-source/`；測試期間來源未變，與目前工作目錄的同一範圍也一致。原 workspace 沒有 Git history，因此沒有虛構 commit／新 release version。文件、稿件及 PDF 有另行保存的 manifests；正式發布 commit、版本與 DOI 仍需作者。

## 1. Reviewer 2 / 3 resolution matrix

以下 Resolved 指本地修訂稿／程式內已完成；不等於已推送至官方 repository、完成正式發行或通過尚未執行的平台測試。

| 項目 | 對應 | 狀態 | 實際證據／剩餘條件 |
| --- | --- | --- | --- |
| macOS damaged-app 調查與 archive 修正 | R3 / P0.1 | **Resolved：已確認的封裝缺陷** | 官方 v1.2.3 EL ZIP 與 GitHub digest 相符，卻沒有 symlinks；解壓後 QtGui.framework strict signature 驗證失敗。受控對照證明舊 ZIP 流程移除 268 links 並破壞原本有效的 app；ditto 保留 links 且驗證通過。`macos/summary.json`。 |
| macOS 正式下載安裝／Gatekeeper | R3 / P0.1 | **Partially resolved** | 新 DM/EL arm64 apps build、strict signature／archive round-trip、native Cocoa windows 均通過，process 已清理。仍為 ad-hoc：spctl 拒絕、沒有 notarization ticket，尚未完成正式 browser-download/Finder 驗證。不能宣稱已全面修復所有 macOS 安裝。 |
| Linux / PyQt5 | R3 / P0.2 | **Partially resolved** | 已建立架構、Qt/X11、offscreen、Agg 指引，核對 pinned PyQt5 Linux x86_64 wheel。實際 Docker daemon 無法連線，**沒有執行 Linux install 或 Qt startup**。`linux/environment.json`。 |
| 最新整合 tests / coverage / wheel | R2、R3 / P0.3 | **Resolved：本機固定版本** | 87 tests；整包 line coverage 45.79%；乾淨 Python 3.11 新 venv 的 standard wheel 安裝、26 imports、21 assertions、11 pins、6 resources、pip check 通過；source/live hashes 一致。 |
| 遠端 CI／正式發布版本整合 | R2、R3 / P0.3 | **Unresolved** | 本機 Numerical QC scope 已同步至整包 branch/JSON coverage；另新增 macOS artifact gate、保留官方跨平台 release workflow 的最小 patch。未 push／觸發遠端；查到的成功 run 是舊 v1.2.3 PyInstaller build，不是本次版本。`remote-ci.json`。 |
| 已有 patch 整合、LaTeX、PDF | R2、R3 / P0.4 | **Resolved：修訂副本** | 核實原稿版本，保留 original main/bib，整合舊 patch 與本輪修正；實際 TeX Live 編譯 27 頁 PDF、32 references、11 figure destinations，無 missing keys／undefined refs／author?／overfull／duplicate anchors。 |
| Support mechanisms | R3 / P1.5 | **Resolved** | README 支援／Issue 回報格式、簡單 bug-report form；live repository metadata 確認 Issues enabled。表單上線仍隨作者發布修改。`github-issues.json`。 |
| Figure 2 output mapping | R3 / P1.6 | **Resolved** | Caption 明確 DM→Fig.7、EL→Figs.8–11，實際 PDF destinations 已檢查。 |
| Figures 3–6 可讀性／Figure 6 typo | R3 / P1.7 | **Resolved：現有圖像的排版改善** | TeX trim/clip 既有 dialog panels、放大排版；沒有捏造 controls。`Those file` 位於 caption，已改為 `Those files`；不需要修改 GUI 字串。 |
| Figures 1、7–11 修正與歷史來源 | R2 / P1.8 | **Partially resolved** | Figure 1 aliases／solid arrows；Figure 7 以已保存 monitors 的**新 illustrative replacement**示範；Figures 8–11 用可核實 captions，Figure 9 移除 progressive-deepening／未證實 RT alignment，Figure 11 說明合法 multi-group vs single-group 路徑。歷史 numerical mapping 仍 awaiting_author。 |
| Method、術語、引用、grouping | R2、R3 / P1.9 | **Resolved：與執行行為一致的文字** | GABA 下標、effective potential、Hz/ms 與 Hz²/ms、EXC=False Python projection、無 fallback alignment、不同 strength grouping、typos／citation 修正。NMDA physical reference 與實際 normalized expression、直接 v 的 Poisson input、BSI calibration boundary 明確區分。 |
| Conductance provenance | R3 / P1.10 | **Partially resolved** | 實際 code formulas／17 default coefficients、Wang primary text/Table 1、0.3 已知來源、source/representation 差異已整理。物理 normalization、31／80、固定 re／ri、各參數調整歷史仍需作者。 |
| Spiking vs rate rationale | R2 / P1.10 | **Partially resolved** | 作者審核草稿已準備，明確承認 rate reduction 可能重現平均行為，沒有 superiority／necessity 或已做 benchmark 的主張；未擅自當成作者已批准文字放入稿件。 |
| Reuse / deployment 文件 | R2、R3 / P1.11 | **Resolved** | task-specific／source-based extensibility、DM/EL PyInstaller 重建、symlink／簽章界線與官方 release patch 已交代。 |
| EL no-decision robustness | 使用者 P2.12 / Reuse | **Resolved** | 僅 plotting layer 保留 missing gaps、有限 axes、缺失 RT 標記；fit 不吃 NaN，少於四個 finite summaries 只顯示 raw points。8 focused regressions，含實際 load/group/draw 與 all-timeout sweep 仍到達既有 save prompt。統計分母與原始 trials 未改。 |
| 外部 trajectories snippet | 使用者 P2.13 | **Resolved** | API 加入既有 loader／read-only adapter 到 NumPy/pandas 的短例子，說明 timeout 缺軌跡、legacy warnings 和 protocol 邊界；沒有新的 converter／GUI export。 |
| 通用 GUI／架構與效能大改 | R2 Summary / scope C | **Optional / deferred** | arbitrary metadata GUI、任意 neuron-model plugin、取消六種 strengths、合併／移除 apps、合併 neurons/synapses、shared-constant 效能調整等均未實作，不當成已解決。採既有程式化擴充路線。 |

## 2. Modified files

| 檔案 | 變更與原因 |
| --- | --- |
| `src/dessine/core/functions.py` | 僅修正 Performance/RT helper 的缺失值、error bars、axis limits／undefined 顯示。 |
| `src/dessine/apps/DESSiNe_EL.py` | 僅 multi-group plotting 的 finite-fit guard、raw-points label、缺失 RT errorbars／annotation。沒有修改 simulation/classifier 或資料儲存。 |
| `tests/test_missing_summaries.py`（新增） | 8 個必要 regression cases，涵蓋 first/middle/all missing、None、multi-group mixed／sufficient fit support，以及 live sweep save reachability。 |
| `README.md` | 最新驗證連結、Linux／macOS 實際支援界線、Support and Reporting Issues、reuse／deployment／author drafts、新 Figure 7、更新 missing-summary 行為。 |
| `.github/ISSUE_TEMPLATE/bug_report.yml`（新增） | OS／版本／錯誤／重現步驟／模擬及 analysis settings。 |
| `.github/workflows/numerical-tests.yml` | 沿用現有 pytest/CI，coverage scope 同步整包、branch 和 JSON artifact。 |
| `.github/workflows/macos-bundle-check.yml`（新增） | 分開的 PR/manual native build／ditto round-trip gate，不替換官方跨平台 release job，也不發布 release。 |
| `pyinstaller/DESSiNe_DMApp.spec`、`DESSiNe_ELApp.spec` | 修正 package-relative entry points、assets／icons、Brian2／Qt packaging。 |
| `pyinstaller/requirements-build.txt`（新增） | 實測的 PyInstaller 6.17.0／hooks／setuptools pins。6.15 的實際 startup failure 保留於 evidence。 |
| `pyinstaller/official-release-workflow.patch`（新增） | 對已核實官方 workflow 的最小修正，保留 triggers、matrix、Windows/Linux 與 release job；patch application 已驗證，尚未遠端套用。 |
| `docs/deployment.md`、`docs/linux_install.md`（新增） | 重建／封裝／簽章與實際平台驗證範圍。 |
| `docs/api.md`、`docs/tutorial.md`、`docs/data_format.md` | 缺失摘要、projection vs classifier、grouping、trajectory snippet 與支援連結同步。 |
| `docs/model_provenance.md`、`docs/scientific_rationale_draft.md`（新增） | 原始碼與 primary sources 的作者審核草稿，沒有捏造校準歷史。 |
| `docs/figure7_replacement.md`（新增）、`docs/figure_data_mapping.md` | 新示範的實際資料／seed／events 與歷史 mapping 分開。JSON 歷史 rows 仍 awaiting_author。 |
| `manuscript/revision/`（新增） | 原稿備份、獨立正式修訂 source/bib/class/assets、可編譯配置、publication Figure 7、canonical PDF 與 README。未覆寫作者外部原稿。 |
| `docs/manuscript_reviewer23.patch`（新增） | 最終 main.tex＋bibliography 差異，可對核實的原稿重建修訂。舊 Reviewer 2 patch 保留。 |
| `VALIDATION.md`、本輪 plan／evidence | 最新結果與歷史 QC 分開；commands、hashes、logs、初始失敗及本報告均保留。 |

`network_set.py`、`validation_analysis.py`、`validation/simulation.py` 保持原 SHA256；既有其他 QC 的 report/report_documents 更新已納入本輪版本，沒有被還原。

## 3. Validation evidence

### 同版本與環境

- [52-input manifest](final-source-manifest.json)：`cc144e93…ff3c1dd8`，來源 `integrated-source/`，測試前後／live 比對一致。
- Python 3.11.13；Brian2 2.9.0；NumPy 2.3.1；SciPy 1.16.1；Matplotlib 3.10.5；PyQt5 5.15.11；pytest 9.2.0、pytest-cov 7.1.0。完整 packages／command／env 見 [test_run.json](tests/test_run.json)。
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` 加入明確 pytest_cov，Matplotlib Agg／Qt offscreen，單一 numerical thread；新 wheel test 則使用另一個全新 no-system-site venv，非 editable、checkout 外 `-I` imports。

### 完整 tests 與 coverage

最新 [tests-final.log](tests/tests-final.log)：**87 passed in 84.53 s**；[JUnit](tests/tests_junit.xml)、[coverage XML](tests/coverage.xml)、[JSON](tests/coverage.json)、[HTML](tests/htmlcov/index.html) 及 [計數摘要](tests/coverage-summary.json) 均為本次產生。

| Scope | Covered / statements | Line coverage | Branch coverage |
| --- | --- | --- | --- |
| 整個 dessine（含未執行 GUI） | 1546 / 3376 | **45.79%** | 35.56% |
| Core | 876 / 1252 | **69.97%** | 53.97% |
| Validation | 432 / 933 | 46.30% | 32.69% |
| Apps | 238 / 1191 | **19.98%** | 18.27% |

Core module line coverage：network_set 82.06%、validation_analysis 88.16%、functions 71.98%、data_generator 31.51%、plot_func 0%。`plot_func` 有獨立實際 DM／publication-render 證據，但沒有把未 instrument 的執行灌入 pytest coverage。Coverage.py 的 line＋branch combined 百分比為 43.79%，與上表 line-only 指標不同。

沒有為美化百分比大量新增測試。舊 79 passed、CI scope 同步前的 87 passed 和 recorder 初期錯誤均分開保留，沒有冒充這次結果。

### Standard wheel

[wheel/README.md](wheel/README.md) 與 [summary.json](wheel/summary.json)：新隔離 Python 3.11 venv 一般 wheel 安裝通過，26 imports／21 assertions、19 Python＋6 resources 的 snapshot→wheel→installed bytes 一致，11 pins 和 Python >=3.11 metadata 相符，`pip check` exit 0。

最新 wheel SHA256：`4c7750e35f49e9bbaf6ee3288ad3161c1319e544d58bc809682af01813549701`。

Runtime 使用已保存且有 hashes 的原始 wheel archives 離線安裝；build 使用 host setuptools 80.9.0／wheel 0.45.1 與 `--no-build-isolation`。未重測網路下載可用性，未發布 PyPI。第一次 cache-tag recovery harness 對 py2/py3 雙標籤處理錯誤的紀錄保留，修正 recorder 後使用另一個全新 venv 重跑。

### macOS applications

[macos/summary.json](macos/summary.json)、[final source binding](macos/final-source-binding.json) 與 [完整診斷](macos/README.md)：macOS 14.4.1 arm64、Python 3.11.13、PyInstaller 6.17.0；兩個 apps 實際 native launch／PID-owned Cocoa windows 與 cleanup 通過。既有 bundle 沒被覆寫。與**本輪最後 source** 的 embedded project code、entry points、六個 declared assets 比對通過。

新 ZIP artifacts：

- [DM](macos/archive-dm617/DESSiNe_DMApp-ditto.zip)，SHA `fb4d6c1271a5b5ddef70861a4044a1b7feabfe53d456627adfb5c6252325fe1b`。
- [EL](macos/archive-el617/DESSiNe_ELApp-ditto.zip)，SHA `adbd7b88053b441e7045de158e9def755aeffc5d69672f65a6ce7061ae1920dc`。

兩個 app 的 268 symlinks 在 ditto 解壓後相同，strict signatures 通過；**這些仍是 ad-hoc 本機測試 artifacts**。Gatekeeper `spctl` exit 3、distribution policy 缺 ticket exit 70、stapler 無 ticket exit 65。此處沒有執行 Developer ID signing、notarization 或 browser-download/Finder acceptance，沒有移除 quarantine／停用 Gatekeeper 作為修復。

### Linux / container

[linux/README.md](linux/README.md)：Docker client 28.1.1 存在，對現有 desktop-linux daemon 的實際查詢失敗；在取得 native service 讀取權限後仍無法連線。沒有安裝 Linux 套件、啟動 Qt 或執行 Linux simulation。官方 PyQt5 5.15.11 wheel metadata 顯示 glibc x86_64／ABI3，未提供 Linux aarch64 wheel。這是靜態平台證據，不能算 Linux runtime pass。

### PDF／圖表／引用

[Canonical PDF](../../../manuscript/revision/DESSiNe_reviewer23_revision.pdf)：**27 頁**，SHA `73038b33476503c520b684ecd35207e3845eba7d28c70e99dbf28fe1a758fad4`。實際 `latexmk -norc -pdf -interaction=nonstopmode -halt-on-error -synctex=1 -outdir=build main.tex` 成功。

32 references、11 figure destinations resolve；沒有 missing keys、undefined refs、`author?`、overfull boxes 或 duplicate anchors；每張 figure、Methods 與 reference pages 已渲染檢查。模板引導文字及 header 已清理，作者資料與原稿一致。仍有兩個 Shinn2018 Vancouver software-entry warnings、三個 inherited class/font warnings、四個 underfull paragraphs，並非完全零 warning；沒有捏造 bibliography fields。見 [final-checks.json](manuscript/final-checks.json)。

新 Figure 7 的 [原始 monitor manifest](figure7/replacement_run/manifest.json) 與 [publication render manifest](figure7/publication/manifest.json) 分別保存一個真實 DM trial 及僅修改字體／版面的重繪。Onset 400 ms、input off 690 ms、displayed crossing 676.3 ms、last sample 1189.9 ms；不是原始研究資料，也不是新的 batch RT 定義。

## 4. Author-required items

1. **研究圖表來源**：Figures 8–11 的確切 PKL／trial IDs、hashes、完整 simulation settings／protocol／producing version、各條件及窗口的 requested／decided／contributing counts。歷史 Figure 7 若需保留原圖，也需原 session；本輪只有另行識別的新 demonstration。
2. **Figure 9 科學決策**：確認時間 origin、window support／lag／binning／normalization。正向 650–1100 ms 的 decision-relative windows 不能從未保存的 tail 恢復；不得把 absolute fallback 當成已證實 RT alignment。需選擇有支持的分析窗口或另行規劃明確標識的新資料，不能在本輪默改 protocol。
3. **Figure 11 定義**：原始 denominator、RT side population／origin、no-decision handling、fit、SD/SEM/CI 及 0% 是否進入 fit。舊圖不能直接回填現行統計定義。
4. **Tutorial datasets**：確認 A/B settings、population/control、六 strengths、trial precision／seeds／protocol，提供可取得的不可變檔案清單。沒有將候選 legacy files 自動變成 confirmed datasets。
5. **模型 normalization 與 conductance provenance**：確認 normalized voltage/gating（尤其 NMDA denominator）、effective coefficients 的物理轉換、31／80、固定 re／ri、0.3 normalization 在現模型的 calibration，以及 inherited／empirical／unresolved 分類與原紀錄。Wang 的 0.3 起源已找到；transfer validity 尚未證實。Wang body/Table 的 ExcBg 1100／1120 差異保留，Liu v2 exact full-text/XML 取得仍為 403。
6. **Scientific scope**：審核 spiking-vs-rate rationale 草稿；沒有進行 matched rate benchmark，不能宣稱必要性或一般優越性。
7. **macOS 發行權限／環境**：有權限的維護者提供 Developer ID／簽章和 notarization 流程，對正式 archive 作乾淨 Mac browser-download＋Finder test。原審稿人的精確 OS／asset／quarantine sequence 仍未提供。
8. **Linux runtime**：在可用的 Docker/devcontainer／真實 Linux x86_64 上執行已準備的指令，保留 install／Qt／headless logs。沒有為了測試修改主機 daemon／VM 設定。
9. **正式 repository/release**：在真正的 Git checkout 整合本次差異、套用官方 release-workflow patch、選擇正式版本並發布對應 commit／archive/data URLs；再核對 Numerical QC 與 macOS gate 的實際 run SHA。這個無 Git history 的工作副本不能替作者發明發布版本。

## 5. Unresolved limitations

- 本輪 local tests／wheel／native app／PDF 可核實；遠端 CI、signed/notarized fresh-download acceptance 與 Linux runtime 尚未通過驗證。這些不同 gate 不互相取代。
- Figures 8–11 numerical provenance 與 quantitative scientific conclusions 未因 caption 修訂而解決。原有 JSON historical rows 仍 `awaiting_author`。
- NMDA／BSI／effective-weight 的物理解釋與校準需要作者決策。沒有為使論文看似與文獻相同而改動模型。Passing tests 只驗證指定的 implemented behavior，不能替代物理 normalization、whole-network stability、sampling precision 或 quantitative paper reproduction。
- Coverage 的 GUI 範圍有限，native launch 只確認初始視窗／runtime，沒有宣稱完整互動式 GUI、Intel Mac、其他 macOS 版本、Windows 或 Linux 全平台通過。
- 六種 strength／最多五個 GUI groups 與 source-based extension 限制保留；未實作 arbitrary GUI grouping、model plugins、新 SDK／converter 或其他大型分析功能。
- 目前 wheel package version 仍為 development `0.0.0`；既有 v1.2.3/Zenodo identifiers 不包含這批尚未發布的修改，稿件已明確區分。

## 6. Final manuscript checklist

### 已完成的本地檢查

- [x] 核實來源稿，保留 main/bib 原稿備份、assets hashes 與可套用 diff。
- [x] Figures 1–11、captions、圖文交叉引用、全部 citation keys 與可讀性檢查。
- [x] Figure 7 replacement、真實 monitor archive／seed／source identity 與原始 historical mapping 分開。
- [x] Method 與實際 estimator／projection／grouping／normalized implementation 一致，沒有暗改科學計算。
- [x] Support、API/tutorial/schema、deployment、缺失值說明與 core/GUI protocol 差異同步。
- [x] 最後同一 source manifest 的全套 tests、整包 coverage、standard wheel、app embedded-source verification；source/live 無 drift。
- [x] 原稿、既有研究資料、舊 PKLs、舊 validation logs 與其他 QC 修改保留。

### 送審前仍需作者核對

- [ ] Figures 8–11 source manifest、trial counts／settings、Figure 9/11 科學與統計定義。
- [ ] A/B tutorial data availability 與實際不可變下載位置；確認採用新的 Figure 7 示範。
- [ ] conductance／NMDA／BSI calibration 和 spiking-rationale 草稿；不要把 source audit 當成原始調參歷史。
- [ ] 作者／affiliation／correspondence、Funding、software citation、Shinn2018 style warnings 與 journal 最終版式。
- [ ] 正式版本號、repository commit、archive DOI 和 README／論文連結都指向包含本次修改的同一版本。
- [ ] Developer ID/notarization、正確保留 symlinks 的 release、乾淨下載 Mac 驗證。
- [ ] 真實 Linux runtime 與該發布 commit 的遠端 CI 結果；不引用舊 tag 的 green build 代替。
