# Nand2Tetris VM Translator（第 11 週，Chapter 7 & 8）

以 Python 3 標準函式庫實作的 Nand2Tetris 虛擬機翻譯器，對應課程 `lecture 7.pdf`（Virtual Machine I）與 `lecture 8.pdf`（Virtual Machine II）。
可將 VM 中間碼（`.vm`）翻譯為 Hack 組合語言（`.asm`），再用官方 `CPUEmulator` 執行驗證。

## 💡 功能特色（Features）

* **算術與邏輯指令（Arithmetic & Logical）**
  * `add`, `sub`, `neg`
  * `eq`, `gt`, `lt`（`true = -1`、`false = 0`，每次比較配唯一標籤 `COMP_TRUE_n / COMP_END_n`）
  * `and`, `or`, `not`
* **記憶體存取指令（Memory Access）**
  * `push` / `pop`
  * 全部 8 個區段：`constant`（僅 push）、`local`、`argument`、`this`、`that`、`temp`、`pointer`、`static`
* **程式流程控制（Program Flow）**
  * `label`、`goto`、`if-goto`
  * 函式內標籤自動加作用域為 `Func$L`，函式外直接用 `L`
* **函式呼叫（Function Calling）**
  * `function f n`：產生進入點 `(f)` 並初始化 `n` 個 `0` 到 `local`
  * `call f n`：依序 `push retAddr、LCL、ARG、THIS、THAT`，設 `ARG = SP-n-5`、`LCL = SP` 後跳轉，返回標籤為 `Caller$ret.N`
  * `return`：用 `R13 = FRAME`、`R14 = RET` 還原呼叫端狀態並跳回

## 🗺️ Standard Mapping（VM 落到 Hack RAM 的方式）

| Segment | 實體位置 | 說明 |
|---|---|---|
| `constant i` | 常數 | `@i; D=A` 後推上堆疊 |
| `local` | `LCL + i` | `pop` 時先經 `R13` 暫存位址 |
| `argument` | `ARG + i` | 同上 |
| `this` | `THIS + i` | 同上 |
| `that` | `THAT + i` | 同上 |
| `temp i` | `R[5+i]`（`5~12`，`i = 0~7`） | 固定位址直接存取 |
| `pointer 0/1` | `THIS / THAT` | `0 → THIS`、`1 → THAT` |
| `static i` | `FileName.i` | 依目前 `.vm` 檔名區分，交給 Assembler 配到 `16~255` |
| stack | `RAM[256...]`，`SP = R0` | `push`：`@SP; A=M; M=D; @SP; M=M+1` |

## 🚀 系統需求（Prerequisites）

* Python 3.x（僅用標準函式庫，無需安裝套件）
* 驗證用：官方 `tools/CPUEmulator.bat`（需 Java）

## 🛠️ 使用方式（Usage）

### 1. 編譯單一檔案（第 7 章測試）

適用於 `SimpleAdd`、`StackTest`、`BasicTest` 等不需要 bootstrap 的獨立測試。

```bash
python w11/VMTranslator.py path/to/SimpleAdd.vm
```

* 輸出：同目錄下產生 `SimpleAdd.asm`
* 注意：此模式**不會**加入 bootstrap（`SP=256` + `call Sys.init`）

### 2. 編譯整個資料夾（第 8 章測試）

適用於 `NestedCall`、`StaticsTest`、`FibonacciElement` 等多檔專案。

```bash
python w11/VMTranslator.py path/to/NestedCall/
python w11/VMTranslator.py path/to/StaticsTest/
python w11/VMTranslator.py path/to/FibonacciElement/
```

* 執行流程：
  1. 若資料夾內含 `Sys.vm`，自動先加 bootstrap（`SP=256`，`call Sys.init 0`）
  2. 依檔名排序合併翻譯全部 `.vm`
* 輸出：在該資料夾下產生與資料夾同名的 `.asm`，例如 `NestedCall/NestedCall.asm`

## 🧪 測試與驗證（Testing）

### 官方驗法（CPUEmulator）

1. 先用本翻譯器產出 `.asm`（見上節）
2. 開啟 `nand2tetris/tools/CPUEmulator.bat`
3. `Load ROM` 載入產生的 `.asm`
4. `Load Script` 載入官方同名 `.tst`
5. 執行，出現 `End of script - Comparison ended successfully` 即通過

### 測試矩陣

| 章節 | 測資 | 輸入形式 | 驗證點 |
|---|---|---|---|
| Ch.7 | `SimpleAdd`、`StackTest` | 單檔 | `JEQ/JGT/JLT`、`COMP_TRUE`、`M=-1` |
| Ch.7 | `BasicTest`、`PointerTest`、`StaticTest` | 單檔 | `LCL/ARG/THIS/THAT`、`R13`、`File.i` |
| Ch.8 | `BasicLoop`、`FibonacciSeries` | 單檔 | `(LOOP)`、`D;JNE` |
| Ch.8 | `SimpleFunction` | 單檔 | `(SimpleFunction.test)`、`R13/R14` |
| Ch.8 | `NestedCall`（`Sys.vm`） | 資料夾 | bootstrap `@256`、`(Sys.main)`、多層 frame |
| Ch.8 | `StaticsTest`（`Sys+Class1+Class2`） | 資料夾 | `Class1./Class2.` static 分離 |
| Ch.8 | `FibonacciElement`（`Sys+Main`） | 資料夾 | 遞迴 `call/return` |

### 快速 smoke test（免開 GUI）

```bash
cd w11
python VMTranslator.py "..\nand2tetris\projects\7\StackArithmetic\StackTest\StackTest.vm"
python VMTranslator.py "..\nand2tetris\projects\8\FunctionCalls\NestedCall"
```

再用關鍵字檢查產出是否合理，例如 `StackTest.asm` 應含 `JEQ/JGT/JLT`，`NestedCall.asm` 應含 `@256`、`Sys.main`、`R13/R14`。測完記得刪掉暫存 `.asm`，避免污染 `projects/`。

## 📁 專案架構說明

```
w11/
├── VMTranslator.py  # 主程式：單檔/資料夾分流、bootstrap 判斷、逐行驅動 Parser + CodeWriter
├── parser.py        # Parser：去 `//` 註解與空白，提供 command_type / arg1 / arg2
├── code_writer.py   # CodeWriter：write_arithmetic / write_push_pop / write_label/goto/if / write_function/call/return / write_init
└── README.md        # 本說明
```

* `Parser` 在第 7 章即解析全部指令（含第 8 章的 `label/call/function`），只管語法不管語意
* `CodeWriter` 負責按 Standard Mapping 產生 Hack 組語，`static` 用 `set_file_name()` 切檔名，`label` 用目前 function 加前綴
* `__pycache__/` 為 Python 自動產生，可忽略不繳交
