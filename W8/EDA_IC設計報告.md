# IC 設計中的 EDA 是什麼？

## 一、摘要

EDA（Electronic Design Automation，電子設計自動化）是利用軟體工具協助設計、模擬、驗證與製造電子電路的技術。在積體電路（IC）設計中，工程師通常不會直接手動畫出數十億個電晶體，而是使用 HDL（Hardware Description Language，硬體描述語言）描述電路，再由 EDA 工具將設計逐步轉換成邏輯閘、標準元件、實體版圖，最後產生可交給晶圓廠製造的檔案。

本報告使用 `veryl2chip` 與 `hack-computer` 的線上版本作為觀察案例，說明 EDA 的基本功能、IC 設計流程、FPGA 與 ASIC 的差異，以及從 HDL 模擬到合成與實體設計的關係。

## 二、EDA 的定義與重要性

EDA 是一組用來輔助電子系統設計的軟體、演算法與流程。它的主要目的包括：

- 將設計者的電路想法轉換為可執行、可驗證的硬體描述。
- 在製造前透過模擬與驗證找出功能錯誤。
- 將 RTL 電路最佳化並轉換為邏輯閘或製程提供的標準元件。
- 自動安排元件位置與連線，控制面積、速度與功耗。
- 產生 FPGA bitstream 或 ASIC 的 GDSII 版圖檔。

EDA 的價值在於降低複雜度與人工作業錯誤。現代處理器、記憶體與通訊晶片的規模很大，若只靠人工繪製電路和版圖，幾乎不可能在合理時間內完成，也難以保證電路功能與製造結果正確。

## 三、IC 設計的主要流程

典型的數位 IC 設計流程如下：

```text
規格需求
   ↓
架構設計
   ↓
RTL/HDL 描述
   ↓
功能模擬與驗證
   ↓
邏輯合成
   ↓
技術映射
   ↓
佈局與繞線
   ↓
時序、功耗、設計規則檢查
   ↓
產生 FPGA bitstream 或 ASIC GDSII
```

### 1. 規格與架構設計

首先決定晶片要完成的功能，例如 CPU、計時器、FIFO、影像處理器或通訊介面。此階段會定義輸入輸出、資料寬度、時脈頻率、延遲、功耗和面積等目標。

### 2. HDL 與 RTL

工程師使用 Verilog、SystemVerilog、VHDL 或 Veryl 等 HDL 描述硬體。RTL（Register Transfer Level）主要描述暫存器、組合邏輯以及資料在時脈週期之間如何傳遞。RTL 不是一般程式語言，執行的對象是硬體電路，因此並行性與時序非常重要。

### 3. 功能模擬與驗證

EDA 模擬器會執行 testbench，給電路輸入訊號，再檢查輸出是否符合預期。波形檢視器可以觀察 clock、reset、資料線與內部訊號，協助找出邏輯錯誤。這個階段尚未真正決定電晶體的位置，重點是確認「功能是否正確」。

### 4. 邏輯合成

邏輯合成器會把 RTL 轉換成邏輯閘或閘級網表（gate-level netlist），例如 AND、OR、MUX、D flip-flop。合成過程會進行布林化簡、共用邏輯、常數傳播與邏輯最佳化，以減少元件數量和延遲。

### 5. 技術映射

同一個 RTL 設計可以實作在不同目標上。FPGA 會映射到 LUT、觸發器、Block RAM 等可程式化資源；ASIC 則會映射到製程 PDK 所提供的標準元件，例如 NAND、INV、MUX 和 DFF。技術映射使抽象的邏輯電路變成特定硬體平台能使用的元件。

### 6. 佈局與繞線

Place and Route（P&R）會決定每個元件的位置，以及元件之間的實體連線。FPGA 的佈局通常是在固定的邏輯區塊中安排 LUT 與連線；ASIC 則要在晶片面積內排列標準元件、建立電源網路、時脈網路並完成金屬繞線。

### 7. 實體驗證

完成版圖後，還要檢查：

- STA（Static Timing Analysis）：確認資料是否能在時脈限制內到達。
- DRC（Design Rule Check）：確認版圖符合製程設計規則。
- LVS（Layout Versus Schematic）：確認版圖與原本的電路連接一致。
- 功耗分析：估計動態功耗、靜態功耗與電源壓降。
- IR drop 與電遷移分析：確認供電與金屬線可靠。

## 四、線上 EDA 實作觀察

### 1. Veryl2chip

Veryl2chip 是以 Veryl HDL 為基礎的開放原始碼 EDA。其線上 IDE 不需安裝軟體，在瀏覽器中即可建立 HDL 專案、編輯模組、執行測試與查看結果。

從工具介面與專案說明可觀察到下列流程：

```text
RTL → Logic → Logic Netlist → Technology-independent Synthesis
```

接著可選擇 FPGA 或 ASIC 後端：

- FPGA：LUT4 技術映射、Placement、Routing、STA，最後輸出 `.asc`、`.pcf` 與 `.bin`。
- ASIC：標準元件映射、Row Placement、時脈樹與繞線、Detail Routing、STA、功耗與 IR drop 分析。
- SKY130 開放製程：可進一步輸出 GDSII，並進行 DRC 檢查。

這個案例清楚展示 EDA 不只是「畫電路圖」，而是將硬體描述一路轉換成可部署或可製造的實體結果。它也提供閘級模擬，能比較 RTL 與合成後電路的功能是否一致。

### 2. Hack Computer 與 Nand2tetris

Hack Computer 是 Nand2tetris 概念的 JavaScript 實作，包含 HDL 模擬器、電路圖檢視器與簡化的 FPGA/ASIC 合成流程。線上 `hdl.html` 可以載入 HDL、執行 `.tst` 測試檔，並查看由元件組成的電路結構。

它的學習價值是由簡單的 Nand 閘開始，逐步建立 Not、And、Mux、加法器、ALU、暫存器與 CPU。使用者可以直接觀察高階元件如何由低階元件組成，理解「硬體描述、模擬和合成」三者的關係。

其迷你 EDA 流程包含：

```text
RTL → Logic Netlist → Technology-independent Synthesis
→ Techmap → Placement → Routing → STA
```

因此，Hack Computer 雖然是教學型工具，仍然反映真實 IC 設計工具的核心概念：先驗證功能，再進行邏輯最佳化、元件映射、實體配置與時序分析。

## 五、FPGA 與 ASIC 的差異

| 項目 | FPGA | ASIC |
|---|---|---|
| 硬體結構 | 預先製造的可程式化 LUT、FF、RAM | 依設計製造專用晶片 |
| 產出 | bitstream | GDSII，交給晶圓廠製造 |
| 修改成本 | 重新燒錄即可 | 通常需要重新投片 |
| 初期成本 | 較低 | 光罩與投片成本高 |
| 效能與功耗 | 通常較差 | 可針對製程最佳化 |
| 適合用途 | 原型、教學、少量產品 | 大量生產、高效能產品 |

Veryl2chip 同時支援 iCE40 FPGA 與 ASIC 流程，適合用來比較兩者。例如相同的 RTL 設計，在 FPGA 中會被轉成 LUT；在 ASIC 中則會被轉成標準元件並配置於晶片版圖。這說明 RTL 可以保持相同，但後端實作和設計限制會不同。

## 六、EDA 中的重要技術

### 1. 合成演算法

合成工具會把高階描述轉換成較低階的邏輯網表，並透過布林代數、圖形化簡與邏輯重組減少硬體成本。好的合成結果通常需要同時考慮面積、速度和功耗，三者之間往往存在取捨。

### 2. 佈局演算法

佈局的目標是讓相關元件距離較近、總線長較短，同時避免元件重疊。教學工具常使用模擬退火等方法搜尋較好的配置；實際商用工具則使用更複雜的最佳化演算法。

### 3. 繞線與時序

繞線決定訊號實際經過哪些金屬線。線長會影響電阻、電容與延遲，因此繞線結果會直接影響最高工作頻率。STA 不需要逐一模擬所有輸入資料，而是以時序模型分析最壞情況路徑。

### 4. PDK 與標準元件庫

ASIC 工具需要 PDK（Process Design Kit）描述製程規則、元件模型、金屬層與版圖限制。Veryl2chip 使用 SKY130 開放 PDK 的標準元件庫，是學習開放源碼 ASIC 流程的重要例子。商業晶片則通常使用晶圓廠提供的私有 PDK。

## 七、與課程資料的關聯

Cornell ECE 5745 的課程資料將 IC 設計分成 HDL、CMOS 元件與電路、全客製設計、自動化設計方法、測試驗證、合成演算法和實體設計自動化等主題。這樣的分類也對應本次線上實作所看到的流程：

- HDL 課程對應 RTL 撰寫與模擬。
- CMOS 課程說明邏輯閘與標準元件的電路基礎。
- Automated Design Methodologies 對應合成、佈局與繞線。
- Testing and Verification 對應 testbench、波形與閘級驗證。
- Physical Design Automation 對應 placement、routing、STA 與版圖檢查。

EDA 電子書中的 EDA 演算法、IC 製程、openRoad、Veryl HDL 與 Veryl2chip 教材，則補充了工具背後的演算法與開放式實作。這些資料顯示，IC 設計不是單一軟體按下按鈕就完成，而是結合電路理論、HDL、演算法、製程規則與驗證方法的完整工程流程。

## 八、實作心得與限制

透過線上工具可以得到以下觀察：

1. HDL 讓設計者以模組化方式描述硬體，能從簡單閘級元件逐步組合成複雜系統。
2. 模擬是必要步驟，因為合成成功不代表功能一定正確。
3. 同一份 RTL 可經由不同後端流程實作為 FPGA 或 ASIC，但面積、速度、功耗和輸出檔案都不同。
4. EDA 工具將抽象的邏輯設計與實際晶片版圖連接起來。
5. 教學型 EDA 能展示核心概念，但在製程模型、容量、精準度和商業 sign-off 能力上，不能完全取代 Synopsys、Cadence 等商業工具。

線上操作也有一些限制，例如瀏覽器執行大型設計時速度有限，部分 ASIC 實體分析是教學用簡化模型，不能直接視為真正投片前的完整驗證結果。因此，線上工具最適合用於學習流程、理解資料格式與建立小型電路。

## 九、結論

IC 設計中的 EDA，是將「電路規格」逐步轉換成「可驗證、可實作、可製造晶片」的一整套自動化工具與方法。它包含 HDL 編碼、功能模擬、邏輯合成、技術映射、佈局繞線、時序分析、功耗分析以及版圖驗證。

Veryl2chip 讓使用者在瀏覽器中看到從 Veryl RTL 到 FPGA bitstream 或 ASIC 版圖的完整流程；Hack Computer 則透過 Nand2tetris 的階層式硬體建構，幫助使用者理解 HDL 模擬、電路結構與簡化 EDA 後端。兩者雖然是開放式或教學型工具，卻能具體說明現代 IC 設計的核心思想：以抽象描述提高設計效率，以自動化演算法處理硬體複雜度，以多層驗證確保最終晶片可靠。

## 十、參考資料

1. ccc-eda, **veryl2chip: An EDA for Veryl HDL**，https://github.com/ccc-eda/veryl2chip/
2. veryl2chip 線上 IDE，https://ccc-eda.github.io/veryl2chip/web/dist/index.html
3. ccc-js, **hack-computer：JavaScript 版 Nand2Tetris 全工具鏈**，https://github.com/ccc-js/hack-computer
4. Hack Computer HDL 線上工具，https://ccc-js.github.io/hack-computer/dist/hdl.html
5. ccc-eda, **EDA 電子書**，https://github.com/ccc-eda/eda-books/tree/main/book
6. Cornell University, **ECE 5745 Complex Digital ASIC Design Handouts**，https://www.csl.cornell.edu/courses/ece5745/handouts.html
