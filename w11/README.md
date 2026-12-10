# Nand2Tetris VM Translator 教學手冊（第 7、8 章）

本專案用 Python 3 標準函式庫實作一個 **VM 譯器（VM Translator）**，把 nand2tetris 虛擬機中間碼（`.vm`）翻譯成 Hack 組合語言（`.asm`），再搭配官方 `CPUEmulator` 執行驗證。

本文件採「教學書」風格，適合第一次接觸 VM 譯器的讀者。會先講概念、再講設計動機，最後給每個指令的逐行對照與常見除錯清單。

---

## 0. 讀本文件前你應該知道

| 概念 | 說明 |
|------|------|
| **栈机（Stack Machine）** | nand2tetris VM 不使用暫存器做運算，所有運算都在「堆疊」上進行：把數字推入堆疊、從堆疊彈出兩個數做運算、再把結果推回去。 |
| **SP（Stack Pointer）** | 對應 Hack `R0`，永遠指向「堆疊下一個可寫入位置」。初始值通常設為 `256`。 |
| **記憶體段** | VM 把記憶體切成 `local`、`argument`、`this`、`that`、`temp`、`pointer`、`static`、`constant` 八個段，對應不同的 Hack RAM 位址規則。 |
| **函數呼叫框架（Call Frame）** | 函數呼叫時需要儲存呼叫端環境（回傳地址、LCL、ARG、THIS、THAT），返回時再還原，這就是第 8 章的核心。 |

---

## 1. 整體架構（為什麼這樣設計？）

譯器分成三個職責明確的模組，方便單獨測試與除錯：

```
.vm 原始碼
   │
   ▼
┌─────────┐
│ Parser  │──► 只負責語法：去除註解、空行，
│         │    辨識指令類型（push/pop/add/eq/call...）
│         │    提供 arg1()、arg2()
└─────────┘
   │
   ▼
┌───────────┐
│ CodeWriter│──► 只負責產出 Hack Assembly：
│           │    算術、記憶體存取、分支、函數呼叫、Bootstrap
│           │    管理標籤計數器、靜態變數檔名前綴
└───────────┘
   │
   ▼
輸出 .asm
```

- **Parser**：不懂語意，只負責把 `.vm` 文字切成結構化指令。
- **CodeWriter**：不讀檔案，只收到指令後產出對應的 Hack 組語。
- **VMTranslator**：編排角色，決定單檔還是資料夾模式，判斷是否要插入 Bootstrap。

---

## 2. 安裝與執行

### 環境需求
- Python 3.x（不用安裝任何外來套件）
- （選用）官方 `nand2tetris/tools/CPUEmulator.bat`，用來跑 `.tst` 測試腳本

### 單一 `.vm` 檔案（第 7 章測試）
```bash
python w11/VMTranslator.py path/to/StackTest.vm
```
- 輸出：`path/to/StackTest.asm`
- **不會**加入 Bootstrap（`SP=256` + `call Sys.init`）

### 整個資料夾（第 8 章多檔案測試）
```bash
python w11/VMTranslator.py path/to/NestedCall/
```
- 輸出：`path/to/NestedCall/NestedCall.asm`
- 若資料夾內有 `Sys.vm`，會自動在開頭插入 Bootstrap：
  ```
  @256
  D=A
  @SP
  M=D
  ```
  接著呼叫 `Sys.init`。
- 所有 `.vm` 依檔名排序合併翻譯。

---

## 3. 指令對照表（逐行 Walkthrough）

下面每個小節都會展示：`.vm` 輸入 → 產出 `.asm` 片段 → 一句話解釋。

### 3.1 算術與邏輯指令

所有算術指令操作對象都是堆疊頂端（SP）。

| `.vm` | 產出 `.asm` 片段 | 說明 |
|-------|------------------|------|
| `push constant 7`<br>`push constant 8`<br>`add` | `@7`<br>`D=A`<br>`@SP`<br>`A=M`<br>`M=D`<br>`@SP`<br>`M=M+1`<br>`@8`<br>`D=A`<br>`@SP`<br>`A=M`<br>`M=D`<br>`@SP`<br>`M=M+1`<br>`@SP`<br>`AM=M-1`<br>`D=M`<br>`A=A-1`<br>`M=D+M` | 先推入 7、8，再彈出兩個數相加，結果推回堆疊。 |
| `sub` | `@SP`<br>`AM=M-1`<br>`D=M`<br>`A=A-1`<br>`M=M-D` | 彈出 y、x，算 `x - y`。 |
| `neg` | `@SP`<br>`A=M-1`<br>`M=-M` | 取堆疊頂端負值。 |
| `eq` | `@SP`<br>`AM=M-1`<br>`D=M`<br>`A=A-1`<br>`D=M-D`<br>`@COMP_TRUE_1`<br>`D;JEQ`<br>`@SP`<br>`A=M-1`<br>`M=0`<br>`@COMP_END_1`<br>`0;JMP`<br>`(COMP_TRUE_1)`<br>`@SP`<br>`A=M-1`<br>`M=-1`<br>`(COMP_END_1)` | 比較兩數相等則寫 `-1`（真），否則寫 `0`（假）。標籤會自動遞增，避免多個 `eq` 撞名。 |
| `gt` / `lt` | 同上，條件跳轉改用 `D;JGT` / `D;JLT` | 大於 / 小於判斷。 |
| `and` / `or` | `M=D&M` / `M=D|M` | 位元與 / 或。 |
| `not` | `@SP`<br>`A=M-1`<br>`M=!M` | 位元非。 |

### 3.2 記憶體存取指令（push / pop）

段與基址對應：

| 段 | Hack 基址 | 範圍 |
|----|-----------|------|
| `local` | `LCL` (`R1`) | `LCL + i` |
| `argument` | `ARG` (`R2`) | `ARG + i` |
| `this` | `THIS` (`R3`) | `THIS + i` |
| `that` | `THAT` (`R4`) | `THAT + i` |
| `temp` | `R5` ~ `R12` | 固定位址 `5+i` |
| `pointer` | `THIS` / `THAT` | `0`→`THIS`，`1`→`THAT` |
| `static` | `FileName.i` | 依 `.vm` 檔名區分 |
| `constant` | 立即數 | 僅支援 `push` |

#### push 範例

`.vm`：`push local 3`

```asm
@3
D=A
@LCL
A=D+M
D=M
@SP
A=M
M=D
@SP
M=M+1
```

解釋：算出 `LCL + 3` 的位址，讀取該記憶體內容到 `D`，再推入堆疊。

#### pop 範例

`.vm`：`pop argument 2`

```asm
@2
D=A
@ARG
D=D+M
@R13
M=D
@SP
AM=M-1
D=M
@R13
A=M
M=D
```

解釋：先把目標位址存到 `R13`（暫存），再彈出堆疊頂端值寫入該位址。`pop constant` 是非法的。

#### static 與多檔案

`.vm` 檔名為 `Main.vm`，指令 `push static 5` 會產出：

```asm
@Main.5
D=M
...
```

這樣多個 `.vm` 合併時，靜態變數不會撞名。

---

### 3.3 程式流程控制

| `.vm` | 產出 `.asm` | 說明 |
|-------|-------------|------|
| `label LOOP` | `(LOOP)` | 宣告標籤。 |
| `goto END` | `@END`<br>`0;JMP` | 無條件跳轉。 |
| `if-goto TRUE` | `@SP`<br>`AM=M-1`<br>`D=M`<br>`@TRUE`<br>`D;JNE` | 彈出堆疊頂端，不為零則跳轉。 |

**作用域規則**：如果在函數內部，標籤會自動加上函數名前綴，例如 `(Main.f$LOOP)`，避免不同函數的同名標籤撞名。

---

### 3.4 函數呼叫（第 8 章重點）

#### function

`.vm`：`function Main.f 2`

```asm
(Main.f)
@SP
A=M
M=0
@SP
M=M+1
@SP
A=M
M=0
@SP
M=M+1
```

進入點標記 `(Main.f)`，然後把 `n_locals` 個 `0` 推入 `local` 段當作區域變數初始值。

#### call

`.vm`：`call Math.add 2`

假設回傳標籤產出為 `Math.add$ret.0`：

```asm
@Math.add$ret.0
D=A
@SP
A=M
M=D
@SP
M=M+1

@LCL
D=M
@SP
A=M
M=D
@SP
M=M+1

@ARG
D=M
@SP
A=M
M=D
@SP
M=M+1

@THIS
D=M
@SP
A=M
M=D
@SP
M=M+1

@THAT
D=M
@SP
A=M
M=D
@SP
M=M+1

@SP
D=M
@5
D=D-A
@2
D=D-A
@ARG
M=D
@SP
D=M
@LCL
M=D
@Math.add
0;JMP
(Math.add$ret.0)
```

**做了什麼？**
1. 將回傳地址、`LCL`、`ARG`、`THIS`、`THAT` 五個值依序壓入堆疊（建立 Call Frame）。
2. 重新設定 `ARG = SP - n_args - 5`，讓 `ARG[0]` 對應呼叫者傳入的第一個參數。
3. 將 `LCL = SP`，新函數的 `local` 段從這裡開始。
4. 跳轉到函數進入點，並在回來後預留回傳標籤。

#### return

`.vm`：`return`

```asm
@LCL
D=M
@R13
M=D          # R13 = FRAME = LCL
@5
A=D-A
D=M
@R14
M=D          # R14 = RET = *(FRAME - 5)
@SP
AM=M-1
D=M
@ARG
A=M
M=D          # *ARG = pop()  （回傳值放回 ARG[0]）
@ARG
D=M
@SP
M=D+1        # SP = ARG + 1
@R13
D=M
@1
A=D-A
D=M
@THAT
M=D          # THAT = *(FRAME - 1)
@R13
D=M
@2
A=D-A
D=M
@THIS
M=D          # THIS = *(FRAME - 2)
@R13
D=M
@3
A=D-A
D=M
@ARG
M=D          # ARG = *(FRAME - 3)
@R13
D=M
@4
A=D-A
D=M
@LCL
M=D          # LCL = *(FRAME - 4)
@R14
A=M
0;JMP        # goto RET
```

**核心邏輯**：用 `R13` 儲存 `FRAME`（舊 `LCL`），用 `R14` 儲存回傳地址 `RET`，然後從 `FRAME-1` 到 `FRAME-4` 依序還原 `THAT`、`THIS`、`ARG`、`LCL`，最後跳回呼叫端。

---

### 3.5 Bootstrap（系統啟動）

多檔案專案啟動時，需要先初始化堆疊並呼叫 `Sys.init`：

```asm
// bootstrap: SP=256; call Sys.init
@256
D=A
@SP
M=D
```

接著譯器會自動呼叫 `write_call("Sys.init", 0)`，壓入 `Sys.init` 的呼叫框架並跳轉。

**單檔案模式不會插入 Bootstrap**，適合第 7 章的獨立測試（如 `StackTest`）。

---

## 4. 逐段實戰範例

### 範例 A：算術（第 7 章）

輸入 `Example.vm`：

```vm
push constant 7
push constant 8
add
push constant 3
sub
pop local 0
```

輸出 `Example.asm` 關鍵片段：

```asm
@7
D=A
@SP
A=M
M=D
@SP
M=M+1
@8
D=A
@SP
A=M
M=D
@SP
M=M+1
@SP
AM=M-1
D=M
A=A-1
M=D+M
@3
D=A
@SP
A=M
M=D
@SP
M=M+1
@SP
AM=M-1
D=M
A=A-1
M=M-D
@3
D=A
@LCL
D=D+M
@R13
M=D
@SP
AM=M-1
D=M
@R13
A=M
M=D
```

執行結果：`local[0]` 儲存 `(7 + 8) - 3 = 12`。

---

### 範例 B：函數呼叫（第 8 章）

輸入片段：

```vm
function Main.main 0
call Main.f 1
push constant 99
return

function Main.f 1
push argument 0
push local 0
add
return
```

輸出會包含：
- `Main.main` 進入點與 `call Main.f 1` 的框架建立
- `Main.f` 進入點與 `n_locals=1` 的初始化
- `return` 時的框架還原與跳回 `Main.main$ret.0`

建議搭配 `CPUEmulator` 的 `.tst` 腳本，逐步單步執行觀察 `SP`、`ARG`、`LCL`、`THIS`、`THAT` 的變化。

---

## 5. 常見錯誤與除錯清單

| 現象 | 可能原因 | 檢查方式 |
|------|----------|----------|
| `eq/gt/lt` 結果都錯 | 比較跳轉條件反了（例如 `eq` 用了 `D;JNE`） | 對照輸出 `.asm`，確認條件碼是 `JEQ` / `JGT` / `JLT` |
| 多檔案合併後組譯失敗 | 靜態變數沒加檔名前綴，造成標籤重複 | 檢查 `static` 段是否格式為 `FileName.i` |
| 函數回傳後崩潰 | `call` / `return` 五個暫存器壓彈順序不對稱 | 確認壓入順序：ret, LCL, ARG, THIS, THAT；彈出還原順序：THAT, THIS, ARG, LCL |
| `pop constant` 報錯 | `constant` 段不支援 `pop` | 這是 VM 規格限制，正確行為 |
| 單檔執行從亂碼開始 | 單檔案模式不插入 Bootstrap，`SP` 沒初始化 | 改用資料夾模式，或手動在 `.asm` 頭部加 `@256; D=A; @SP; M=D` |
| `temp` 段索引超出 0~7 | `temp` 只能 `0~7`（對應 `R5~R12`） | 檢查 `.vm` 裡的 `temp i` 參數 |
| `pointer` 索引不是 0/1 | `pointer` 只能 `0`（THIS）或 `1`（THAT） | 檢查 `.vm` 裡的 `pointer i` 參數 |

---

## 6. 專案檔案說明

```
w11/
├── VMTranslator.py   # 主程式：單檔 / 資料夾分流、Bootstrap 判斷、驅動 Parser + CodeWriter
├── parser.py         # Parser：去除 // 註解與空白，提供 command_type / arg1 / arg2
├── code_writer.py    # CodeWriter：產出 Hack Assembly（算術、push/pop、分支、function/call/return、Bootstrap）
└── README.md         # 本教學說明
```

- `parser.py`：只管語法，不管語意。`command_type()` 回傳字串常量（如 `C_PUSH`），`arg1()` / `arg2()` 提供參數。
- `code_writer.py`：收到指令後直接寫入 `.asm`；標籤計數器內部遞增，避免 `eq/gt/lt` 撞名；`static` 用 `set_file_name()` 設定的檔名作前綴。
- `VMTranslator.py`：判斷輸入是單檔還是資料夾；若為資料夾且偵測到 `Sys.vm`，會在輸出 `.asm` 開頭寫入 Bootstrap。

---

## 7. 建議學習順序

1. 先跑單檔 `.vm`（如 `StackTest`），看 `.asm` 輸出，確認算術與 `push/pop` 正確。
2. 用 `CPUEmulator` 載入 `.asm` 與對應 `.tst`，觀察堆疊變化。
3. 進入多檔案專案（如 `NestedCall`），確認 Bootstrap 與 `Sys.init` 正確啟動。
4. 單步追蹤 `call` / `return`，確認 `ARG`、`LCL`、`THIS`、`THAT` 框架還原無誤。

---

## 8. 參考資料

- nand2tetris 官方課程：Chapter 7（Virtual Machine I）、Chapter 8（Virtual Machine II）
- 邏輯參考（僅用於架構思考，未直接複製程式碼）：
  - https://github.com/ccc115a/co/tree/main/nand2tetris/08
  - https://github.com/ccc-js/hack-computer/tree/main/lib/vm

---

> 本說明僅用於教學與課程作業參考，所有 `.py` 實作皆為本專案原創，未直接複製上述參考倉庫原始碼。