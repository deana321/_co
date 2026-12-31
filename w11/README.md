# nand2tetris VM Translator

本資料夾完成 nand2tetris 第 7、8 章的 VM Translator。程式會把 `.vm` 虛擬機指令翻譯成 Hack assembly `.asm`，可使用 nand2tetris 的 CPU Emulator 驗證結果。

## 1. 資料夾內容

```text
w11/
├── VMTranslator.py   # 程式入口，處理單檔或資料夾
├── parser.py         # 讀取並解析 VM 指令
├── code_writer.py    # 將 VM 指令寫成 Hack assembly
└── README.md         # 本說明文件
```

## 2. 執行環境

- Python 3
- 不需要額外安裝套件
- 可選：nand2tetris `CPUEmulator`，用於執行 `.tst` 測試

請在專案根目錄執行以下指令。若目前已在 `w11` 資料夾，也可以把 `w11/VMTranslator.py` 改成 `VMTranslator.py`。

## 3. VM Translator 的工作流程

### 步驟 1：選擇輸入

`VMTranslator.py` 接受一個參數：

- `.vm` 檔案：只翻譯該檔案，輸出同名 `.asm`
- 資料夾：收集資料夾內所有 `.vm`，依檔名排序後合併輸出

資料夾輸出檔名為資料夾名稱，例如：

```text
StackTest.vm       -> StackTest.asm
FunctionCalls/     -> FunctionCalls/FunctionCalls.asm
```

### 步驟 2：Parser 讀取指令

`parser.py` 會依序完成：

1. 移除 `//` 後面的註解
2. 移除空白行
3. 將每行切成 tokens
4. 判斷指令種類
5. 提供 `arg1()` 與 `arg2()` 取得參數

例如：

```vm
push constant 7
```

解析結果為：

```text
command_type() = C_PUSH
arg1()         = constant
arg2()         = 7
```

### 步驟 3：CodeWriter 產生 assembly

`code_writer.py` 不直接讀取 VM 檔案，只接收 Parser 解析後的指令，再輸出 Hack assembly。這樣 Parser 負責語法，CodeWriter 負責翻譯，兩個模組的工作互不混合。

### 步驟 4：關閉輸出檔案

所有 VM 檔案翻譯完成後，`VMTranslator.py` 關閉 `.asm` 輸出檔案並顯示輸出路徑。

## 4. 第 7 章：堆疊與記憶體存取

### 4.1 Stack arithmetic

支援以下指令：

```text
add sub neg eq gt lt and or not
```

Hack VM 是 stack machine。二元運算會從 stack 取出 `x`、`y`，將結果放回原本的位置：

```text
add: x + y
sub: x - y
eq : x == y
gt : x > y
lt : x < y
```

比較指令輸出 VM 規定的布林值：

- true：`-1`
- false：`0`

每一個 `eq`、`gt`、`lt` 都使用不同的 assembly label，避免多次比較造成 label 重複。

### 4.2 Memory access

支援八個 VM segment：

| VM segment | Hack 對應 |
| --- | --- |
| `constant` | 直接使用數值，只能 `push` |
| `local` | `LCL + index` |
| `argument` | `ARG + index` |
| `this` | `THIS + index` |
| `that` | `THAT + index` |
| `temp` | RAM `5` 到 `12` |
| `pointer` | index `0` 是 `THIS`，index `1` 是 `THAT` |
| `static` | `FileName.index` |

#### push constant

```vm
push constant 7
```

主要步驟：

1. 將 `7` 放入 `D`
2. 以 `SP` 找到 stack 頂端
3. 寫入數值
4. `SP = SP + 1`

#### pop local

```vm
pop local 2
```

主要步驟：

1. 計算 `LCL + 2`
2. 將目標位址暫存於 `R13`
3. 從 stack 取出頂端資料
4. 寫入目標位址

`R13`、`R14` 是 VM Translator 使用的暫存器；它們不是 VM 的 stack segment。

#### static

如果 `Main.vm` 有：

```vm
push static 3
```

輸出的 assembly 會使用：

```asm
@Main.3
```

檔名作為前綴可以避免不同 VM 檔案的 static 變數互相衝突。

## 5. 第 8 章：流程控制與函數

### 5.1 Program flow

支援：

```text
label LOOP
goto LOOP
if-goto LOOP
```

函數內的 label 會加上函數名稱：

```text
function Main.main 0
label LOOP
```

會產生：

```asm
(Main.main$LOOP)
```

這可避免不同函數使用相同 label 名稱時發生衝突。`if-goto` 會先 pop stack，只有數值不為 `0` 才跳轉。

### 5.2 function

```vm
function Main.main 2
```

會建立 `(Main.main)` label，並把兩個 local 變數初始化為 `0`。因此 `nLocals` 等於幾，就會將幾個 `0` 推入 stack。

### 5.3 call

```vm
call Main.main 2
```

呼叫函數時依序執行：

1. 產生唯一的 return label
2. 將 return address 推入 stack
3. 將舊的 `LCL`、`ARG`、`THIS`、`THAT` 推入 stack
4. 設定 `ARG = SP - nArgs - 5`
5. 設定 `LCL = SP`
6. 跳到函數入口
7. 建立 return label，等待函數返回

每次 call 都使用全域遞增的 return 編號，避免不同檔案或函數產生相同 label。

### 5.4 return

`return` 使用兩個暫存器保存目前 call frame：

```text
R13 = FRAME = LCL
R14 = RET = *(FRAME - 5)
```

接著：

1. 將函數結果寫入呼叫者的 `*ARG`
2. 設定 `SP = ARG + 1`
3. 由 `FRAME - 1` 到 `FRAME - 4` 還原 `THAT`、`THIS`、`ARG`、`LCL`
4. 跳回 `RET`

這是第 8 章函數巢狀呼叫與遞迴能正常運作的核心。

## 6. Bootstrap

當輸入是資料夾，且資料夾中有 `Sys.vm` 時，程式會自動產生 bootstrap：

```asm
@256
D=A
@SP
M=D
```

接著執行：

```text
call Sys.init 0
```

原因是完整 Jack 程式必須從 `Sys.init` 開始執行。

單一 `.vm` 檔案模式不會自動加入 bootstrap，適合第 7 章的獨立測試。

## 7. 執行第 7 章測試

在專案根目錄執行：

```bash
python w11/VMTranslator.py nand2tetris/projects/7/StackArithmetic/SimpleAdd/SimpleAdd.vm
python w11/VMTranslator.py nand2tetris/projects/7/StackArithmetic/StackTest/StackTest.vm
python w11/VMTranslator.py nand2tetris/projects/7/MemoryAccess/BasicTest/BasicTest.vm
python w11/VMTranslator.py nand2tetris/projects/7/MemoryAccess/PointerTest/PointerTest.vm
python w11/VMTranslator.py nand2tetris/projects/7/MemoryAccess/StaticTest/StaticTest.vm
```

每個指令會產生對應的 `.asm`。接著可以用官方 CPU Emulator 開啟 `.tst` 檔案，執行並檢查 `.cmp` 期望結果。

## 8. 執行第 8 章測試

流程控制測試：

```bash
python w11/VMTranslator.py nand2tetris/projects/8/ProgramFlow/BasicLoop/BasicLoop.vm
python w11/VMTranslator.py nand2tetris/projects/8/ProgramFlow/FibonacciSeries/FibonacciSeries.vm
```

函數呼叫測試：

```bash
python w11/VMTranslator.py nand2tetris/projects/8/FunctionCalls/SimpleFunction/SimpleFunction.vm
python w11/VMTranslator.py nand2tetris/projects/8/FunctionCalls/NestedCall
python w11/VMTranslator.py nand2tetris/projects/8/FunctionCalls/FibonacciElement
python w11/VMTranslator.py nand2tetris/projects/8/FunctionCalls/StaticsTest
```

有多個 `.vm` 或包含 `Sys.vm` 的測試，應使用資料夾路徑，而不是只指定其中一個檔案。

## 9. 先檢查 Python 語法

```bash
python -m py_compile w11/VMTranslator.py w11/parser.py w11/code_writer.py
```

如果沒有輸出，代表 Python 語法檢查成功。

## 10. 常見問題

### 輸出檔案沒有 bootstrap

確認使用的是資料夾模式，而且該資料夾內存在檔名為 `Sys.vm` 的檔案。單檔模式刻意不加入 bootstrap。

### `pop constant` 失敗

這是非法 VM 指令。`constant` segment 只能使用 `push constant index`。

### pointer index 錯誤

`pointer` 只接受 `0` 或 `1`：

```text
pointer 0 -> THIS
pointer 1 -> THAT
```

### temp index 錯誤

`temp` 只接受 `0` 到 `7`，對應 RAM `5` 到 `12`。

### 比較結果錯誤

確認 true 使用 `-1`，false 使用 `0`，並檢查 `eq`、`gt`、`lt` 是否分別使用 `JEQ`、`JGT`、`JLT`。

### 函數返回後跳錯位置

檢查 call 的保存順序是否為：

```text
return address, LCL, ARG, THIS, THAT
```

以及 return 是否依序還原：

```text
THAT, THIS, ARG, LCL
```

## 11. 參考資料

- nand2tetris Chapter 7：Virtual Machine I
- nand2tetris Chapter 8：Virtual Machine II
- https://github.com/ccc115a/co/tree/main/nand2tetris/08
- https://github.com/ccc-js/hack-computer/tree/main/lib/vm

本資料夾的程式以 VM Translator 規格為基礎自行實作，參考資料用於確認指令格式、stack frame 與函數呼叫流程。
