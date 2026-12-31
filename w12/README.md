# nand2tetris Project 11：Jack 編譯器

本資料夾包含使用 Python 實作的 Jack 語言編譯器。編譯器會把 `.jack` 原始程式碼轉換成 Hack VM Code，對應 nand2tetris 第 11 章 Project 11。

## 1. 資料夾內容

| 檔案 | 功能 |
|---|---|
| `Main.py` | 程式入口，可編譯單一檔案或整個資料夾 |
| `JackTokenizer.py` | 移除註解，將 Jack 程式切成 token |
| `SymbolTable.py` | 管理 class scope 與 subroutine scope 的符號 |
| `VMWriter.py` | 輸出 VM 指令 |
| `CompilationEngine.py` | 依 Jack 語法分析並產生 VM Code |
| `test/` | 本地功能測試程式 |
| `project11/` | Project 11 測試程式的編譯輸出 |

## 2. 執行環境

- Python 3.6 或更新版本
- 不需要安裝第三方套件
- 若要執行 VM Code，需要 nand2tetris 的 VM Emulator

## 3. 編譯器實作流程

### 步驟 1：讀取 Jack 原始碼

`Main.py` 接收 `.jack` 檔案或資料夾路徑：

```text
python Main.py input.jack
python Main.py input_folder
```

如果輸入的是資料夾，程式會依檔名排序，編譯其中所有 `.jack` 檔案。

### 步驟 2：Tokenizer 切詞

`JackTokenizer.py` 會處理：

- 單行註解 `//`
- 區塊註解 `/* ... */`
- 空白與換行
- keyword
- symbol
- identifier
- integer constant
- string constant

例如：

```jack
let x = x + 1;
```

會被切成：

```text
let, x, =, x, +, 1, ;
```

### 步驟 3：建立 Symbol Table

`SymbolTable.py` 管理變數的名稱、型別、種類與索引。

Class scope：

- `static`
- `field`

Subroutine scope：

- `argument`
- `local`

VM Code 使用的 segment 對應如下：

| Jack 種類 | VM segment |
|---|---|
| `static` | `static` |
| `field` | `this` |
| `argument` | `argument` |
| `local` | `local` |

### 步驟 4：語法分析與 VM Code 產生

`CompilationEngine.py` 使用遞迴下降方式分析 Jack 語法，並直接呼叫 `VMWriter.py` 產生 VM Code。

支援的語法包括：

- class declaration
- class variable declaration
- subroutine declaration
- parameter list
- local variable declaration
- let statement
- if/else statement
- while statement
- do statement
- return statement
- expression 與 term
- array access
- method、function 與 constructor call

### 步驟 5：輸出 VM Code

`VMWriter.py` 將指令寫入與 Jack 檔案同名的 `.vm` 檔案。

例如：

```text
Main.jack -> Main.vm
```

## 4. 特殊語法的編譯方式

### Constructor

Constructor 會配置 field 所需的記憶體：

```text
push constant field_count
call Memory.alloc 1
pop pointer 0
```

### Method

Method 的第一個 argument 是物件參考，會設定為 `this`：

```text
push argument 0
pop pointer 0
```

### 陣列

陣列讀取會計算 base address 加上 index，並使用 `that` segment：

```text
push base
push index
add
pop pointer 1
push that 0
```

### 字串

字串會先建立 String 物件，再逐字元加入：

```text
push constant length
call String.new 1
push constant character
call String.appendChar 2
```

### 乘法與除法

Jack 的 `*` 與 `/` 會呼叫標準函式庫：

```text
call Math.multiply 2
call Math.divide 2
```

## 5. 執行本地測試

在 `w12` 資料夾執行：

```powershell
python Main.py test
```

會編譯：

```text
test/Main.jack
test/TestArray.jack
test/TestIf.jack
test/TestWhile.jack
```

預期會產生：

```text
test/Main.vm
test/TestArray.vm
test/TestIf.vm
test/TestWhile.vm
```

也可以只編譯單一檔案：

```powershell
python Main.py test/Main.jack
```

## 6. 使用 Project 11 測試

Project 11 包含以下測試程式：

| 測試 | 主要功能 |
|---|---|
| `Seven` | 整數與算術運算 |
| `ConvertToBin` | if、while、陣列與函式呼叫 |
| `Square` | constructor、method、field 與物件 |
| `Average` | 陣列、字串與輸入 |
| `Pong` | 多個 class、物件與遊戲邏輯 |
| `ComplexArrays` | 複雜陣列運算 |

以 `Seven` 為例：

```powershell
python Main.py ..\11\Seven
```

編譯整個 Project 11 資料夾：

```powershell
python Main.py ..\11\Square
python Main.py ..\11\Pong
```

編譯完成後，使用 nand2tetris VM Emulator 開啟產生的 `.vm` 檔案，依各測試的說明檢查畫面或 RAM 結果。

## 7. 已完成的驗證

本編譯器已測試以下內容：

- 本地四個測試程式成功編譯
- Project 11 的 Seven 成功編譯
- Project 11 的 ConvertToBin 成功編譯
- Project 11 的 Average 成功編譯
- Project 11 的 ComplexArrays 成功編譯
- Project 11 的 Pong 所有 Jack 檔案成功編譯
- Project 11 的 Square 所有 Jack 檔案成功編譯
- Python 語法檢查通過：

```powershell
python -m py_compile Main.py CompilationEngine.py JackTokenizer.py SymbolTable.py VMWriter.py
```

## 8. 常見問題

### 找不到 Python

請確認已安裝 Python，並使用：

```powershell
python --version
```

### 產生的 VM Code 沒有畫面輸出

編譯器只負責產生 VM Code。需要搭配 nand2tetris VM Emulator，以及 Project 12 的標準函式庫，例如 `Memory.vm`、`Math.vm`、`String.vm` 與 `Output.vm`。

### `undefined variable`

表示 Jack 程式使用了未宣告的變數。請先確認變數是否宣告在正確的 class 或 subroutine scope。

### 方法呼叫參數數量錯誤

方法呼叫會自動將物件參考作為第一個參數。編譯器會對下列形式分別處理：

```jack
method();
object.method();
Class.function();
```

## 9. 完整使用流程摘要

1. 將 `.jack` 原始碼放入目標資料夾。
2. 進入 `w12` 資料夾。
3. 使用 `python Main.py 目標路徑` 執行編譯。
4. 確認同名 `.vm` 檔案已產生。
5. 使用 VM Emulator 開啟 `.vm` 檔案。
6. 根據 Project 11 的測試說明檢查執行結果。
