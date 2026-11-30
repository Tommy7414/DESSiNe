# Figure 9–11：最小修正

確切歷史 PKL 與圖片的對應仍待作者確認。不得把「metadata 相似」寫成「找到原圖的數據」。本包不更改論文原圖，提供以下安全圖說與可識別的新 validation 圖。

## Figure 9

刪除「early windows are shallow and later windows deepen」與「RT aligned」的未證實解讀。歷史圖片的曲線不是單調變化；時間原點沒有由圖片獨立確定。對已查核的 700-trial、0% evidence、EI=IE=1.25 archived cohort，422 條保存軌跡在六個正 RT 時間窗均落到舊版 absolute-time fallback。這是 cohort-specific 查核，不代表已確認截圖就是這組輸入。

**Safe caption:** Historical time-window potential display. Six overlapping 200-ms windows begin at 650, 700, 750, 800, 850, and 900 ms, over the displayed state range of approximately ±15 Hz. The curves vary non-monotonically. Exact source trials, time origin and generating settings remain to be confirmed; this illustration does not establish RT alignment, progressive well deepening or disappearance of an opposing attractor.

最省事的稿件處理方式：撤回此圖的機制性論證，移至歷史 GUI 示範或刪除此圖。新的 window-support validation 圖可放 Supplement，明確標示共同支援不足，不能當成原 Figure 9 的成功重現。

## Figure 10

歷史圖使用 arbitrary units、不同 baseline/reference，不能直接與新版 Hz²/ms 的 U(0)=0 數值比較。

**Safe caption:** Historical full-scale potential comparison. The visible legends identify the connectivity settings, but complete numerical provenance, counts, normalization and generating version remain unverified. The curves demonstrate the overlay interface and do not independently validate BSI or a universal landscape topology.

新 validation 圖 `validation_landscape_sampling.png` 同時顯示可識別 archived cohorts 的正確積分曲線、有效/請求 trial 數與 sampling failures。若用它替換主文圖，必須採用新圖說與 cohort 數據，不能延用原截圖的 provenance。

## Figure 11

新圖 `validation_behavior.png` 使用已完成的 360-trial held-out confirmation：兩種設定 × 六個 evidence levels × 30 trials/cell。這不是原歷史圖的同一批資料，也不是同一個 selective mapping。

**Caption for the new validation figure:** Held-out fixed-stimulus validation of unselective and mapped-selective configurations. Each condition/evidence cell contains 30 requested trials. Panels show conditional accuracy at positive evidence, stimulus-relative mean decision time from both choice populations with descriptive SD, and no-decision probability. Fraction intervals are Wilson 95% intervals. Trials use 300-ms background, 2000-ms stimulus, a 60-Hz decision threshold and dt=0.1 ms; no-decision trials remain in the reported counts. The mapped setting has opposite/same E→I and I→E weight ratios of 0.60 and 0.70. These results establish configuration-specific descriptive trends, not original-model quantitative identity or selective-inhibition efficiency improvement.

## QC 與 Example Usage 的分工

- QC：上述四項 functional checks、實際 automated-test 結果、取樣與 dt sensitivity、qualitative benchmark、失敗及限制。
- Example Usage：如何設定、執行、匯出、重載與畫圖；連到現有 tutorial/API/data-format 文件。
- 不在 Example Usage 再寫一套「預期一定出現」的中央障壁、逐窗加深或效率改善，以免把操作示例誤當科學驗證。
