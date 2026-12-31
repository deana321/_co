# IC 設計 EDA 報告實作說明

本資料夾的主題是「IC 設計的 EDA 是什麼？」。本文件說明本次報告的製作流程、使用的工具、操作步驟與最後產出。

## 一、資料夾內容

```text
W8/
├── README.md
└── EDA_IC設計報告.md
```

- `README.md`：說明本資料夾的操作流程與研究方法。
- `EDA_IC設計報告.md`：IC 設計 EDA 的完整報告。

## 二、研究目標

本次實作希望了解以下問題：

1. EDA 是什麼？
2. EDA 在 IC 設計中扮演什麼角色？
3. HDL、模擬、合成、佈局與繞線之間有什麼關係？
4. FPGA 與 ASIC 的設計流程有什麼差異？
5. 如何使用線上工具觀察一個簡化的 IC 設計流程？

## 三、使用的參考工具

### 1. Veryl2chip

專案網址：<https://github.com/ccc-eda/veryl2chip/>

線上 IDE：<https://ccc-eda.github.io/veryl2chip/web/dist/index.html>

Veryl2chip 是以 Veryl HDL 為基礎的開放原始碼 EDA，支援：

- HDL 編輯與語法檢查
- RTL 模擬與 testbench
- 邏輯合成
- FPGA 技術映射、佈局與繞線
- ASIC 標準元件流程
- 靜態時序分析（STA）
- 功耗與 IR drop 分析
- SKY130 PDK 與 GDSII 輸出

### 2. Hack Computer

專案網址：<https://github.com/ccc-js/hack-computer>

線上 HDL 工具：<https://ccc-js.github.io/hack-computer/dist/hdl.html>

Hack Computer 是 Nand2tetris 的 JavaScript 實作，支援：

- HDL 電路描述
- `.tst` 測試檔執行
- 電路圖檢視
- 從 Nand 閘逐步建立 CPU
- 簡化的 FPGA/ASIC 合成流程

### 3. EDA 電子書

網址：<https://github.com/ccc-eda/eda-books/tree/main/book>

閱讀其中的 EDA 演算法、IC 製程、openRoad、Veryl HDL 與 Veryl2chip 教材，用來補充 EDA 背後的演算法與實體設計概念。

### 4. Cornell ECE 5745

網址：<https://www.csl.cornell.edu/courses/ece5745/handouts.html>

參考課程中的 HDL、CMOS、合成演算法、實體設計自動化與驗證資料，對照實際 IC 設計流程。

## 四、操作流程

### 步驟 1：了解 HDL

先使用 Hack Computer 線上工具，觀察 HDL 如何描述硬體。從簡單的 `Not`、`And`、`Or`、`Mux` 等邏輯元件開始，再組合成加法器、ALU、暫存器與 CPU。

HDL 的重點不是像一般程式語言一樣依序執行指令，而是描述硬體元件及其連接方式。多個元件可以同時運作，因此必須注意訊號方向、組合邏輯與時脈邏輯。

### 步驟 2：執行測試

在 Hack Computer 的 HDL 頁面載入範例，使用測試檔驗證電路輸出。測試檔會提供輸入訊號，模擬器則將實際輸出與預期結果比較。

此步驟的目的，是在進入合成以前先確認功能正確。若測試失敗，應先修正 HDL，而不是直接進行後端流程。

### 步驟 3：觀察電路圖

使用 Hack Computer 的電路圖檢視功能，查看一個高階模組如何由下層元件組成。可以逐層點入模組，直到看到基本邏輯閘或 DFF。

這能說明 HDL 模組化設計與實際邏輯電路之間的關係，也能幫助理解階層式硬體設計。

### 步驟 4：使用 Veryl2chip 建立或開啟範例

開啟 Veryl2chip 線上 IDE，選擇範例專案或建立新的 Veryl 模組。先閱讀模組的輸入、輸出、時脈與測試程式，確認設計的功能。

### 步驟 5：執行 RTL 模擬

執行 testbench，確認 RTL 模擬結果。若工具提供波形檢視器，可觀察 clock、reset、輸入、輸出與內部訊號的變化。

RTL 模擬主要回答：

> 電路的功能是否符合規格？

### 步驟 6：執行邏輯合成

使用合成功能將 RTL 轉換成邏輯網表。此時可以觀察設計由高階 HDL 轉換成 AND、OR、MUX、DFF 或其他基本邏輯元件。

合成工具可能會進行布林化簡、常數傳播、邏輯共用與閘數最佳化。

### 步驟 7：觀察 FPGA 流程

在 FPGA 目標下，設計會經過：

```text
RTL
→ Logic Netlist
→ Technology-independent Synthesis
→ LUT4 Techmap
→ Placement
→ Routing
→ Timing Analysis
```

最後可以產生 FPGA 使用的 bitstream。FPGA 不需要重新製造晶片，而是將 bitstream 寫入現有的可程式化硬體。

### 步驟 8：觀察 ASIC 流程

在 ASIC 目標下，設計會經過：

```text
RTL
→ Logic Netlist
→ Standard Cell Mapping
→ Row Placement
→ Clock Tree / Global Routing
→ Detail Routing
→ Timing Analysis
→ Power / IR Drop
→ GDSII
```

ASIC 流程需要使用製程的 PDK 與標準元件庫。完成後的 GDSII 是實體版圖資料，可作為後續製造流程的輸入。

### 步驟 9：比較 FPGA 與 ASIC

記錄兩種流程的差異：

| 比較項目 | FPGA | ASIC |
|---|---|---|
| 實作方式 | 使用可程式化 LUT 與連線 | 使用製程標準元件與金屬層 |
| 最終輸出 | bitstream | GDSII |
| 修改方式 | 重新燒錄 | 通常需要重新投片 |
| 量產成本 | 初期較低 | 初期較高 |
| 效能與功耗 | 通常較不理想 | 可針對製程最佳化 |

### 步驟 10：整理報告

將查到的資料與線上工具觀察結果整理成 `EDA_IC設計報告.md`，內容包括 EDA 定義、設計流程、工具實作、FPGA/ASIC 比較、EDA 演算法與操作心得。

## 五、從操作中得到的結果

本次操作觀察到：

1. HDL 可以用模組化方式描述複雜硬體。
2. Testbench 與波形可以在製造前找出功能錯誤。
3. 邏輯合成會將 RTL 轉換為閘級網表。
4. FPGA 會將邏輯映射到 LUT，ASIC 則會映射到標準元件。
5. Placement 與 Routing 會影響面積、訊號延遲與最高工作頻率。
6. STA、功耗分析、DRC 與 LVS 是確認晶片能否可靠工作的必要檢查。
7. EDA 將抽象的 HDL 設計連接到實際 FPGA 或 ASIC 實體硬體。

## 六、如何重現本次流程

1. 使用瀏覽器開啟 Hack Computer HDL 工具：
   <https://ccc-js.github.io/hack-computer/dist/hdl.html>
2. 載入或選擇簡單的 HDL 範例。
3. 執行測試並查看輸出與電路圖。
4. 開啟 Veryl2chip 線上 IDE：
   <https://ccc-eda.github.io/veryl2chip/web/dist/index.html>
5. 選擇範例專案，執行 RTL 模擬。
6. 依序查看合成、技術映射、Placement、Routing 與 Timing 階段。
7. 切換 FPGA 與 ASIC 後端，比較兩者的報告與輸出檔案。
8. 閱讀 `EDA_IC設計報告.md`，查看完整整理結果。

## 七、限制

本次使用的是線上教學型與開放原始碼工具，因此有以下限制：

- 大型設計受瀏覽器效能限制。
- 教學用 ASIC 流程不能完全取代商業 EDA 的 sign-off 流程。
- 線上模擬結果不等同於實際晶圓製造後的量測結果。
- 若要正式投片，仍需使用正確的 PDK、標準元件庫與晶圓廠驗證流程。

## 八、參考資料

1. <https://github.com/ccc-eda/veryl2chip/>
2. <https://ccc-eda.github.io/veryl2chip/web/dist/index.html>
3. <https://github.com/ccc-js/hack-computer>
4. <https://ccc-js.github.io/hack-computer/dist/hdl.html>
5. <https://github.com/ccc-eda/eda-books/tree/main/book>
6. <https://www.csl.cornell.edu/courses/ece5745/handouts.html>
