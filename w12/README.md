# w12 - nand2tetris Project 11: Jack 編譯器

本資料夾包含 nand2tetris 第 11 章 Jack 語言編譯器的完整實作，以及對應的教學說明書。

## 專案結構

```
w12/
├── JackTokenizer.py      # Jack 原始碼切詞器
├── SymbolTable.py        # 兩層作用域符號表
├── VMWriter.py           # VM 指令產生器
├── CompilationEngine.py  # 遞迴下剖析編譯器 (Jack → VM)
├── Main.py               # 命令列進入點
├── README.md             # 本說明文件
├── test/
│   ├── Main.jack / Main.vb          (1 + (3*2) = 7)
│   ├── TestIf.jack / TestIf.vm      (if-else)
│   ├── TestWhile.jack / TestWhile.vm (while 迴圈)
│   └── TestArray.jack / TestArray.vm (陣列讀寫)
└── docs/
    ├── 01_使用說明.md    # 使用者手冊
    ├── 02_實作原理.md    # 開發者手冊 / 語法對應表
    └── 03_測試驗證.md    # 六個測試程式驗證指南 + Google Drive 檔案說明
```

## 快速開始

```bash
# 編譯單一檔案
python Main.py test/Main.jack

# 編譯整個資料夾
python Main.py test/
```

編譯後會產出對應的 `.vm` 檔案，可載入 nand2tetris VM Emulator 執行。

## 測試程式

請依序測試 Project 11 的六個測試程式：

1. **Seven** - 算術運算
2. **ConvertToBin** - 流程控制 (if/while/let/do/return)
3. **Square** - 物件導向 (建構子/方法/欄位)
4. **Average** - 陣列與字串
5. **Pong** - 完整遊戲應用 (物件 + 靜態變數)
6. **ComplexArrays** - 複雜陣列參考

詳細驗證步驟請參見 `docs/03_測試驗證.md`。

## Google Drive 測試檔案

額外測試來源（需自行下載）：
- `https://drive.google.com/file/d/1O-129lGOVNQ8XU7J4z0SGgbp7gPUv0sj/view`
- `https://drive.google.com/file/d/1CYOcXKxfAwRHaOERvoyuNKSwdlxMo_e3/view`

下載後將 `.jack` 放入編譯器產出 `.vm`，以 `diff` 比對期望輸出。

## 說明書語言

所有說明書皆為 **繁體中文 Markdown** 格式。
