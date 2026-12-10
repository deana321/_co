# w12 - nand2tetris Project 11: Jack 編譯器教學書

本教學書說明 `w12/` 資料夾內 Jack 編譯器的完整實作與使用方式，適用於 nand2tetris 第 11 章（Jack 編譯器）課程作業。

---

## 1. 專案簡介

本編譯器將 Jack 原始碼（`.jack`）編譯為 Hack 虛擬機碼（`.vm`），可搭配 nand2tetris VM Emulator 執行測試。實作內容對應第 11 章 Project 11 規格，包含語法分析與程式碼產生兩大模組。

假設：輸入的 Jack 原始碼無語法錯誤，編譯器不需處理錯誤回報。

---

## 2. 資料夾結構

```
w12/
├── JackTokenizer.py      # 切詞器：將 .jack 原始碼切分為 token
├── SymbolTable.py        # 符號表：兩層作用域（類別 / 子程式）
├── VMWriter.py           # VM 寫入器：產出 VM 指令文字
├── CompilationEngine.py  # 編譯引擎：遞迴下剖析，產生 VM 碼
├── Main.py               # 進入點：命令列執行編譯
├── README.md             # 本教學說明書
├── test/                 # 本地測試範例
│   ├── Main.jack / Main.vm          (1 + (3*2) = 7)
│   ├── TestIf.jack / TestIf.vm      (if-else)
│   ├── TestWhile.jack / TestWhile.vm (while 迴圈)
│   └── TestArray.jack / TestArray.vm (陣列讀寫)
└── docs/
    ├── 01_使用說明.md    # 使用者手冊（編譯與執行步驟）
    ├── 02_實作原理.md    # 開發者手冊（模組與語法對應表）
    └── 03_測試驗證.md    # 六個標準測試程式驗證指南
```

---

## 3. 環境需求

- Python 3.6 以上
- 無需安裝第三方套件，僅使用 Python 標準函式庫
- 測試時需 nand2tetris VM Emulator（另行安裝）

---

## 4. 編譯器使用方式

從 `w12/` 目錄執行：

### 編譯單一 .jack 檔案

```bash
python Main.py path/to/SomeProgram.jack
```

產出同名的 `.vm` 檔案（例如 `SomeProgram.vm`）。

### 編譯整個資料夾

```bash
python Main.py path/to/ProjectFolder
```

會編譯該資料夾內所有 `.jack` 檔案，各自產出對應的 `.vm` 檔案。

### 本地測試範例

```bash
python Main.py test/Main.jack
python Main.py test/TestIf.jack
python Main.py test/TestWhile.jack
python Main.py test/TestArray.jack
```

---

## 5. 各模組功能說明

| 模組 | 檔案 | 職責 |
|------|------|------|
| JackTokenizer | `JackTokenizer.py` | 去除註解與空白，切出 keyword / symbol / identifier / integerConstant / stringConstant token |
| SymbolTable | `SymbolTable.py` | 維護類別層級（static/field）與子程式層級（argument/local）符號表，支援 define / varCount / kindOf / typeOf / indexOf |
| VMWriter | `VMWriter.py` | 產出 VM 指令：push / pop / arithmetic / call / function / label / goto / if-goto / return |
| CompilationEngine | `CompilationEngine.py` | 遞迴下剖析器，依 Jack 語法產生類別、子程式、陳述式、運算式的 VM 碼 |
| Main | `Main.py` | 命令列進入點，支援單一檔案或資料夾編譯 |

---

## 6. Jack 語法對 VM 指令對應表

### 運算式（Expression）

| Jack 語法 | VM 指令 |
|-----------|---------|
| integerConstant | `push constant <value>` |
| stringConstant | `String.new` + 多次 `String.appendChar` |
| true | `push constant 0` + `not` |
| false / null | `push constant 0` |
| this | `push pointer 0` |
| varName | `push <segment> <index>` |
| varName[expr] | `push base`, `push expr`, `add`, `pop pointer 1`, `push that 0` |
| `(` expr `)` | 同 expr |
| `-term` | `neg` |
| `~term` | `not` |
| term + term | `add` |
| term - term | `sub` |
| term & term | `and` |
| term \| term | `or` |
| term < term | `lt` |
| term > term | `gt` |
| term = term | `eq` |
| term \* term | `call Math.multiply 2` |
| term / term | `call Math.divide 2` |

### 陳述式（Statement）

| Jack 語法 | VM 指令 |
|-----------|---------|
| `let x = expr` | 編譯 expr，`pop <segment> <index>` |
| `let x[expr] = expr` | 編譯 base 與 index，`add`，`pop pointer 1`，編譯值，`pop that 0` |
| `do subCall()` | 編譯子程式呼叫，`pop temp 0`（捨棄回傳值） |
| `if (expr) { ... } else { ... }` | 編譯 expr，`not`，`if-goto L1`，陳述式，`goto L2`，`label L1`，[else 陳述式]，`label L2` |
| `while (expr) { ... }` | `label L1`，編譯 expr，`not`，`if-goto L2`，陳述式，`goto L1`，`label L2` |
| `return expr` | 編譯 expr，`return` |
| `return` (void) | `push constant 0`，`return` |

### 子程式呼叫（Subroutine Call）

| Jack 語法 | VM 指令 |
|-----------|---------|
| `subroutineName(args)`（同類別） | 若為 method，先 `push pointer 0`；編譯 args；`call ClassName.subroutineName nArgs` |
| `varName.subroutineName(args)` | `push <kind> <index>`（物件參考）；編譯 args；`call Type.subroutineName nArgs` |
| `ClassName.subroutineName(args)` | 編譯 args；`call ClassName.subroutineName nArgs` |

### 子程式宣告

| Jack 語法 | VM 指令 |
|-----------|---------|
| `constructor` | `push constant nFields`，`call Memory.alloc 1`，`pop pointer 0` |
| `method` | `push argument 0`，`pop pointer 0` |
| `function` | 無額外初始化 |
| 函式進入點 | `function ClassName.subroutineName nLocals` |

---

## 7. 測試流程（Project 11 六個標準測試程式）

建議依以下順序逐一測試：

| 順序 | 程式 | 測試重點 | VM Emulator 驗證 |
|------|------|---------|----------------|
| 1 | Seven | 算術運算、`do`、`return` | 執行後螢幕左上角顯示 `7` |
| 2 | ConvertToBin | if/while/do/let/return，無陣列與方法 | 設定 `RAM[8000]` 十進位值，執行後檢查 `RAM[8001]`–`RAM[8016]` 為二進位位元（非 -1） |
| 3 | Square | 建構子、方法、欄位、方法呼叫 | 方向鍵移動、z/x 調整大小、q 退出 |
| 4 | Average | 陣列、字串、使用者輸入 | 依螢幕指示輸入整數序列，確認平均值正確 |
| 5 | Pong | 物件、靜態變數、完整遊戲 | 遊玩並得分，確認分數顯示正確 |
| 6 | ComplexArrays | 複雜陣列參考與運算式 | 執行後「預期結果」與「實際結果」完全相同 |

詳細驗證步驟請參見 `docs/03_測試驗證.md`。

---

## 8. 兩個 Google Drive 測試檔案

您提供的額外測試來源（需自行下載）：

- `https://drive.google.com/file/d/1O-129lGOVNQ8XU7J4z0SGgbp7gPUv0sj/view`
- `https://drive.google.com/file/d/1CYOcXKxfAwRHaOERvoyuNKSwdlxMo_e3/view`

使用方式：

1. 下載兩個檔案並解壓。
2. 確認內容是否包含 `.jack` 原始碼與期望的 `.vm` 輸出。
3. 將 `.jack` 放入編譯器，產出 `.vm`。
4. 以 `diff` 逐行比對產出 `.vm` 與期望 `.vm`：
   ```bash
   diff MyOutput.vm ExpectedOutput.vm
   ```
5. 將 `.vm` 載入 VM Emulator，依各程式說明進行行為驗證。

---

## 9. 常見錯誤與除錯

| 現象 | 可能原因 | 檢查方式 |
|------|---------|---------|
| VM Emulator 出現 `null pointer` | 忘記 `pop pointer 0` 初始化 this | 檢查 method/constructor 開頭 |
| 陣列存取錯誤 | `add` / `pointer` / `that` 順序錯誤 | 對照 `compileLet` 與 `compileTerm` 陣列分支 |
| 字串輸出錯誤 | `String.new` / `String.appendChar` 參數數量錯誤 | 確認 `call String.new 1` 與 `call String.appendChar 2` |
| 算術結果錯誤 | `*` 或 `/` 未呼叫 `Math.multiply` / `Math.divide` | 檢查 `compileExpression` op 分支 |
| 子程式呼叫引數錯誤 | `nArgs` 沒有正確加上 `this` | 檢查 method/varName.subroutineCall 的引數計數 |

---

## 10. 最終驗證標準

六個標準測試程式全部通過 VM Emulator 行為驗證，且產出的 `.vm` 與期望輸出（若有）經 `diff` 比對無差異，即視為編譯器正確完成 Project 11。

---

## 11. 說明書語言

所有說明書皆為 **繁體中文 Markdown** 格式，位於 `docs/` 資料夾：
- `01_使用說明.md`：使用者手冊（編譯與執行）
- `02_實作原理.md`：開發者手冊（模組與語法對應）
- `03_測試驗證.md`：測試指南（六個標準程式驗證）
