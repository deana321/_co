# nand2tetris Hack 組譯器

本資料夾實作 nand2tetris Project 6 的 Hack 組譯器。組譯器會將 `.asm` 組合語言檔轉換成 Hack CPU 可執行的 `.hack` 二進位機器碼檔。

## 檔案說明

- `Assembler.py`：組譯器主程式。
- `README.md`：本說明文件。
- `*.asm`：輸入的 Hack 組合語言檔。
- `*.hack`：組譯後的 16 位元二進位輸出檔。

## 執行方式

在本資料夾中執行：

```bash
python Assembler.py input.asm
```

程式會自動產生同名的 `input.hack`。也可以指定輸出檔：

```bash
python Assembler.py input.asm output.hack
```

成功時，每一行輸出都是 16 個 `0` 或 `1`，並顯示組譯的指令數量。

## 組譯流程

### 第一步：讀取與清理文字

1. 開啟輸入的 `.asm` 檔案。
2. 移除 `//` 後面的註解。
3. 移除每行前後的空白。
4. 忽略空白行與純註解行。

### 第二步：第一次掃描，建立 Label 表

組譯器逐行掃描程式，計算每一條真正的 A-instruction 或 C-instruction 所在的 ROM 位址。

例如：

```asm
(LOOP)
@i
D=M
```

`LOOP` 不會產生機器碼，因此 `LOOP` 的位址是下一條指令 `@i` 的 ROM 位址。

第一次掃描會加入以下符號：

- Label，例如 `(LOOP)`
- 預定義符號，例如 `SP`、`LCL`、`R0` 到 `R15`、`SCREEN`、`KBD`

### 第三步：第二次掃描，轉換指令

第二次掃描將每一條指令轉換成 16 位元二進位碼。

#### A-instruction

格式：

```asm
@value
```

輸出格式是：

```text
0vvvvvvvvvvvvvvv
```

數字會直接轉成 15 位元；未定義的符號會從 RAM 位址 `16` 開始依序配置。

例如：

```asm
@21
```

會轉換為：

```text
0000000000010101
```

#### C-instruction

格式：

```asm
dest=comp;jump
```

輸出格式是：

```text
111accccccdddjjj
```

程式使用 Hack 規格中的三張編碼表：

- `comp`：計算內容與 `a` 位元
- `dest`：結果寫入的暫存器
- `jump`：跳躍條件

例如：

```asm
D=M+1
```

會分解成：

- `dest = D`
- `comp = M+1`
- `jump = null`

最後組合成完整的 16 位元指令。

### 第四步：寫出 `.hack` 檔案

所有指令轉換完成後，程式會將結果逐行寫入輸出檔。每行代表一條 Hack 指令，不包含額外的組合語言註解。

## 支援的符號

預定義符號如下：

| 符號 | 位址 |
|---|---:|
| `SP` | 0 |
| `LCL` | 1 |
| `ARG` | 2 |
| `THIS` | 3 |
| `THAT` | 4 |
| `R0` 到 `R15` | 0 到 15 |
| `SCREEN` | 16384 |
| `KBD` | 24576 |

自訂變數會從 RAM `16` 開始配置。

## 錯誤檢查

組譯器會檢查：

- 不存在的輸入檔案
- 無效的 Label 名稱
- 重複的 Label
- 空的 A-instruction
- 無效的 `dest`、`comp` 或 `jump`
- 超過 15 位元範圍的 A-instruction 位址
- 重複使用 `=` 或 `;` 的錯誤 C-instruction

錯誤訊息會包含發生錯誤的原始行號。

## 測試與驗證

先確認 Python 語法正確：

```bash
python -m py_compile Assembler.py
```

再使用範例程式組譯：

```bash
python Assembler.py Add.asm Add.hack
```

驗證時應確認：

1. 輸出檔案可以正常產生。
2. 每行長度都是 16 個字元。
3. 每個字元都只有 `0` 或 `1`。
4. Label 跳躍位址正確。
5. 變數依序從 RAM `16` 開始配置。
