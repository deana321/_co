# w10 / Assembler.py 組譯器說明書

本目錄包含 nand2tetris 第 6 章的 **Hack 組譯器（Assembler）**：  
`Assembler.py` 讀取 `.asm` 組合語言原始碼，輸出 `.hack` 二進位機器碼（每行 16 個 `0/1` 字元）。

---

## 1. 什麼是 nand2tetris 的組譯器？

nand2tetris（從 Nand 到 Tetris）是一本由計算機科學元素組成的課程/書籍。第 6 章的任務是寫一個 **組譯器**，它的工作是把人類可讀的 Hack 組合語言（`.asm`），翻譯成 CPU 能直接執行的 16 位元二進位指令（`.hack`）。

### Hack 指令有兩種：

| 類型 | 格式 | 範例 | 二進位格式 |
|------|------|------|------------|
| A-instruction | `@value` 或 `@symbol` | `@2`, `@R0`, `@LOOP` | `0` + 15 位元位址 |
| C-instruction | `dest=comp;jump` | `D=D+A`, `0;JMP`, `D;JLE` | `111` + `comp(7)` + `dest(3)` + `jump(3)` |

還有 **label（標籤）**，格式為 `(LOOP)`，只在組譯時使用，不會變成指令。

### 符號表
組譯器需要一個符號表，把名稱對應到數字地址：

- **預載入**：`SP=0`, `LCL=1`, `ARG=2`, `THIS=3`, `THAT=4`, `R0`~`R15`，`SCREEN=16384`, `KBD=24576`
- **Label**：Pass 1 時登錄，對應某條指令的 ROM 位址
- **變數**：Pass 2 時遇到未知符號，從 RAM[16] 開始依序分配

---

## 2. 組譯器執行流程（兩遍掃描）

組譯器分為 **Pass 1** 與 **Pass 2** 兩遍，這是 nand2tetris 規定的標準做法。

### Pass 1（第一遍）
掃描所有行：
- 空行與 `//` 註解：忽略
- `(LABEL)`：將 label 名稱登錄到符號表，值為目前的 **ROM 位址**；label 不佔用 ROM 位址
- `@xxx` 或 `dest=comp;jump`：是真正的指令，ROM 位址加 1，並記錄下來等 Pass 2 處理

### Pass 2（第二遍）
對 Pass 1 記錄的每條實際指令編碼：
- A-instruction：符號轉為數字（預載入符號 / label / 新變數），然後轉成 15 位元二進位，前面加 `0`
- C-instruction：查表將 `comp`、`dest`、`jump` 轉為對應的 7/3/3 位元二進位，前面加 `111`

最後把每行 16 位元寫入 `.hack` 檔。

---

## 3. 檔案結構

```
w10/
├── Assembler.py        # 組譯器主程式（本檔案）
└── README.md           # 這份說明書
```

---

## 4. 如何使用

### 執行
```powershell
python Assembler.py 輸入.asm [輸出.hack]
```

- 若不給輸出檔名，預設會用輸入檔的同名，副檔名改為 `.hack`
- 範例：
  ```powershell
  python Assembler.py ..\nand2tetris\projects\6\add\Add.asm Add.hack
  ```

### 測試建議
你可以用 nand2tetris 工具目錄下的 `.asm` 檔來測試：
- `projects/6/add/Add.asm`
- `projects/6/rect/Rect.asm`（含 label 與變數）
- `projects/6/rect/RectL.asm`（無符號版本，適合先測基本編碼）

輸出的 `.hack` 應每行正好 16 個 `0`/`1` 字元。

---

## 5. 程式碼逐段說明（你每一步寫了什麼）

以下是 `Assembler.py` 的邏輯拆解，對應到實作中的每個部分：

### 5.1 編碼表（常數字典）
```python
COMP = { "0": "0101010", "1": "0111111", ... }
DEST = { "null": "000", "M": "001", ... }
JUMP = { "null": "000", "JGT": "001", ... }
```
這三個字典直接來自 nand2tetris 第 6 章規格，負責把 C-instruction 的 `comp`、`dest`、`jump` 助記詞轉成二進位字串。

### 5.2 預載入符號表
```python
PREDEFINED_SYMBOLS = { "SP":0, "LCL":1, ..., "R15":15, "SCREEN":16384, "KBD":24576 }
```
硬體與暫存器的預設名稱對應，組譯一開始就載入，不需要使用者先定義。

### 5.3 `strip_comment_and_whitespace(line)`
去除 `//` 之後的註解、前後空白；若行變空則回傳 `None`（代表這行不用處理）。

### 5.4 `parse_line(line)`
辨識這行是 A-instruction、`(LABEL)` 還是 C-instruction：
- 以 `(` 開頭且以 `)` 結尾 → `("L", label名稱)`
- 以 `@` 開頭 → `("A", 符號或數字)`
- 其他 → `("C", (dest, comp, jump))`，會拆解 `dest=comp;jump` 中的 `=` 與 `;`，缺少的部分預設為 `"null"`

### 5.5 `Assembler` 類別
這是組譯器的核心，包含：

- `__init__`：複製預載入符號表，準備變數分配計數器（從 16 開始）
- `first_pass(lines)`：第一遍掃描，登錄 label 到符號表，並收集所有實際指令（A/C）到 `self.instructions`
- `resolve_symbol(symbol)`：把 A-instruction 的符號轉成數字；若是新變數則從 RAM[16] 依序分配並登錄
- `assemble_a_instruction(symbol)`：A-instruction 編碼，`0` + 15 位元位址
- `assemble_c_instruction(dest, comp, jump)`：C-instruction 編碼，`111` + comp(7) + dest(3) + jump(3)
- `second_pass()`：對 Pass 1 收集的指令逐一編碼，回傳二進位行列表
- `assemble_file(input_path, output_path)`：讀檔 → Pass 1 → Pass 2 → 寫 `.hack`

### 5.6 `main(argv)` 與 CLI 入口
處理命令列參數，預設輸出檔名，呼叫 `Assembler.assemble_file`，最後印出組譯完成訊息與行數。

---

## 6. 擴充或修改建議

- 若要支援錯誤偵錯（例如顯示哪一行哪個符號有問題），可在 `parse_line` / `resolve_symbol` 中記錄原始行號並拋出更詳細的例外。
- 若要用其他語言重寫（C、Java 等），邏輯完全相同：兩遍掃描 + 查表編碼 + 符號表。
- 目前輸出是純文字的 `0/1` 字串；若要輸出真正的二進位位元組檔，可將每 8 位元轉成一個 byte。

---

## 7. 參考

- nand2tetris 第 6 章：Assembler 規格
- `nand2tetris/projects/6/` 目錄下的 `.asm` 範例檔
