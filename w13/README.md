# nand2tetris 第 12 章：Hack 作業系統 (OS)

本文件說明 nand2tetris (The Elements of Computing Systems) 第 12 章 Hack 作業系統的設計與運作原理。  
作業系統以 **Jack 語言** 撰寫，執行於 **Hack 電腦 / VM Emulator** 之上，提供 Jack 程式執行所需的系統服務（數學運算、記憶體管理、螢幕顯示、鍵盤輸入、系統控制與字串/陣列操作）。

專案路徑：`nand2tetris/projects/12/`  
課程：計算機結構（115 學年上學期，金門大學資訊工程系）

---

## 1. 系統總覽

Hack 作業系統並非傳統意義的多工作業系統（沒有行程排程、沒有檔案系統、沒有使用者權限），而是一組以 Jack 類別實作的 **函式庫式作業系統**。Jack 編譯器在編譯 Jack 程式時，會自動產生對 OS 函式的呼叫；這些函式最終編譯為 VM 指令，在 VM Emulator 上執行。

### 1.1 模組架構

本作業系統包含以下 8 個 Jack 類別，依底層依賴關係大致可分為四層：

```
┌─────────────────────────────────────────────────────────────┐
│ 應用層 (User Jack Programs)                                 │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│ 系統服務層                                                  │
│  Sys.jack     : 初始化、暫停、錯誤顯示、程式終止            │
│  Keyboard.jack: 鍵盤輸入 (keyPressed, readChar, readLine…) │
│  Output.jack  : 文字輸出 (printChar, printString, printInt)│
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│ 圖形顯示層                                                  │
│  Screen.jack  : 像素級繪圖 (drawPixel, drawLine, …)        │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│ 基礎運算與記憶層                                            │
│  Math.jack    : 乘除、開方、max/min/abs (由 Jack 編譯器呼叫)│
│  Memory.jack  : RAM 讀寫 (peek/poke) 與記憶體分配 (alloc)   │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────┐
│ 資料結構層                                                  │
│  String.jack  : 字串操作 (new, appendChar, intValue…)      │
│  Array.jack   : 陣列物件 (new, dispose)                    │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 模組一覽表

| 檔案 | 類別 | 職責 | 備註 |
|------|------|------|------|
| `Sys.jack` | `Sys` | 作業系統初始化、程式終止、等待、錯誤顯示 | 系統入口點 |
| `Keyboard.jack` | `Keyboard` | 鍵盤輸入、字元與行讀取 | 與螢幕互動回聲 |
| `Screen.jack` | `Screen` | 像素、線條、矩形、圓形繪圖 | 512×256 像素 |
| `Output.jack` | `Output` | 文字輸出與游標控制 | 固定字型 23×64 字元格 |
| `Math.jack` | `Math` | 整數乘除、開方、最大/最小/絕對值 | Jack 編譯器自動呼叫 |
| `Memory.jack` | `Memory` | RAM 讀寫、動態記憶體配置/釋放 | 32K 字元 RAM |
| `String.jack` | `String` | 字串建立、字元存取、整數轉換 | 物件導向字串 |
| `Array.jack` | `Array` | 陣列建立與銷毀 | Jack 語言內建陣列型別 |

---

## 2. 各模組詳細設計與 API

### 2.1 Sys — 系統控制

提供作業系統最基本的生命週期管理。

- `function void init()`：執行所有 OS 初始化作業。
- `function void halt()`：停止程式執行。
- `function void wait(int duration)`：等待約 `duration` 毫秒後返回。
- `function void error(int errorCode)`：顯示 `ERR<errorCode>` 並停止執行。

### 2.2 Keyboard — 鍵盤輸入

處理鍵盤事件與文字輸入。

- `function void init()`：初始化鍵盤。
- `function char keyPressed()`：回傳目前按下的鍵字元；無按鍵時回傳 0。
- `function char readChar()`：等待按鍵並放開，回傳該字元並回聲至螢幕。
- `function String readLine(String message)`：顯示訊息，讀取至換行，支援退格，回傳字串。
- `function int readInt(String message)`：顯示訊息，讀取至第一個非數字字元，回傳整數值。

### 2.3 Screen — 像素圖形顯示

直接操作 Hack 實體螢幕（512 列 × 256 欄，座標原點於左上角 (0,0)）。

- `function void init()`：初始化螢幕。
- `function void clearScreen()`：清除整個螢幕。
- `function void setColor(boolean b)`：設定後續繪圖顏色（true = 黑，false = 白）。
- `function void drawPixel(int x, int y)`：繪製單一像素。
- `function void drawLine(int x1, int y1, int x2, int y2)`：繪製線段。
- `function void drawRectangle(int x1, int y1, int x2, int y2)`：繪製填充矩形。
- `function void drawCircle(int x, int y, int r)`：繪製填充圓形 (r ≤ 181)。

### 2.4 Output — 文字輸出

建立於 `Screen` 之上的文字終端機，使用固定字型（每字元 11×8 像素框，含間距），螢幕格線為 23 列 × 64 欄，游標標示下一個輸出位置。

- `function void init()`：初始化螢幕，游標定位於左上角 (0,0)。
- `function void initMap()`：初始化字元點陣圖表 (`charMaps`)。
- `function void create(int index, …)`：建立指定字元索引的 11 行點陣圖。
- `function Array getMap(char c)`：取得字元點陣圖；非可列印字元回傳黑方塊。
- `function void moveCursor(int i, int j)`：移動游標至第 i 列第 j 欄並清除該處字元。
- `function void printChar(char c)`：於游標處顯示字元，游標右移一欄。
- `function void printString(String s)`：顯示字串，游標適度前進。
- `function void printInt(int i)`：顯示整數。
- `function void println()`：游標移至下一列開頭。
- `function void backSpace()`：游標回退一欄。

### 2.5 Math — 數學運算庫

所有函式執行時間為 O(n)，n 為兩補數整數位元數（Hack 為 16）。Jack 編譯器偵測到 `*` 與 `/` 運算子時，會轉換為對 `Math.multiply` / `Math.divide` 的呼叫。

- `function void init()`：初始化 `powersOfTwo` 陣列 (2⁰ … 2¹⁵)。
- `function int multiply(int x, int y)`：回傳 x × y。
- `function int divide(int x, int y)`：回傳 x / y 的整數部分。
- `function int sqrt(int x)`：回傳 √x 的整數部分。
- `function int max(int a, int b)`：回傳較大值。
- `function int min(int a, int b)`：回傳較小值。
- `function int abs(int x)`：回傳 |x|。

### 2.6 Memory — 記憶體管理

Hack RAM 共 32,768 個字元，每字元 16 位元二進位數。

- `function void init()`：初始化記憶體管理。
- `function int peek(int address)`：回傳 RAM[address]。
- `function void poke(int address, int value)`：將 value 寫入 RAM[address]。
- `function int alloc(int size)`：尋找可用記憶體區塊並回傳基址參考。
- `function void deAlloc(Array o)`：釋放指定陣列物件佔用的記憶體。

### 2.7 String — 字串物件

物件導向字串類別，支援動態長度與字元操作。

- `constructor String new(int maxLength)`：建立最大長度為 maxLength 的空字串。
- `method void dispose()`：釋放該字串。
- `method int length()`：回傳目前長度。
- `method char charAt(int j)`：回傳第 j 個字元。
- `method void setCharAt(int j, char c)`：設定第 j 個字元。
- `method String appendChar(char c)`：在字串末端追加字元並回傳自身。
- `method void eraseLastChar()`：刪除最後一個字元。
- `method int intValue()`：解析字串為整數，直到遇到非數字字元。
- `method void setInt(int val)`：將字串設為 val 的十進位表示。
- `function char newLine()` / `function char backSpace()` / `function char doubleQuote()`：回傳特殊字元。

### 2.8 Array — 陣列物件

Jack 語言中陣列皆為 `Array` 類別的實例，支援 `arr[i]` 語法存取，各元素可為基本型別或任意物件型別。

- `function Array new(int size)`：建立指定大小的陣列。
- `method void dispose()`：釋放該陣列。

---

## 3. 運作原理

### 3.1 編譯與執行管線

```
Jack 原始碼 (.jack)
        │
        ▼
Jack 編譯器 (JackCompiler)
        │  (偵測 *, / 等運算子時，自動呼叫 Math.multiply/divide 等 OS 函式)
        ▼
VM 中間碼 (.vm)
        │
        ▼
VM Emulator (載入 .vm 與 Hack 作業系統 VM 碼)
        │
        ▼
Hack CPU 模擬執行 (16-bit, 兩補數, 32K RAM, 512×256 螢幕)
```

Jack 作業系統原始碼本身先經 Jack 編譯器編譯為 VM 碼，連同使用者撰寫的 Jack 程式一起載入 VM Emulator。使用者程式透過**系統呼叫約定**（調用 OS 類別的靜態/成員函式）取得作業系統服務。

### 3.2 系統呼叫約定

Jack 程式直接呼叫 OS 類別的函式（例如 `Math.multiply(2, 3)`、`Keyboard.readChar()`、`Screen.drawPixel(10, 20)`）。Jack 編譯器將這些呼叫轉譯為 VM 的 `call` 指令；VM Emulator 執行時，對應的 OS 函式 VM 碼會被執行，最終映射到 Hack CPU 的記憶體與 I/O 記憶體映射（如鍵盤與螢幕對應的記憶體位置）。

### 3.3 硬體約束與資料表示

| 項目 | 規格 |
|------|------|
| 字長 | 16 位元 |
| 整數表示 | 兩補數 (two's complement) |
| RAM 容量 | 32,768 字元 (0 … 32767) |
| 螢幕解析度 | 512 列 × 256 欄 |
| 文字格線 | 23 列 × 64 欄 (固定字型) |
| 字元編碼 | ASCII，並擴充特殊鍵 (new line=128, backspace=129, 方向鍵等) |

---

## 4. 教學延伸：演算法原理細節

本章節說明各 OS 模組中較為核心的演算法實作思維，適合作為中階教學參考。

### 4.1 Math.multiply — 移位加法 (Shift-and-Add)

Hack CPU 沒有原生乘法指令，因此 `Math.multiply` 必須以軟體方式實作。常見做法為 **移位加法**：以被乘數的每一位元為基準，若該位元為 1，則將乘數左移對應位數後累加。

擬代碼：

```
function int multiply(int x, int y) {
    var int result;
    var int i;
    let result = 0;
    let i = 0;
    while (i < 16) {
        if ((y & (1 << i)) != 0) {
            let result = result + (x << i);
        }
        let i = i + 1;
    }
    return result;
}
```

注意事項：
- 需處理兩補數負數：可先記錄 x 與 y 的符號，取絕對值計算，最後依符號補回正負。
- 中間結果可能超過 16 位元，需截斷或處理溢出。
- 時間複雜度為 O(16)，即 O(n)，n 為位元數。

### 4.2 Math.divide — 長除法 (Long Division)

除法同樣無原生指令，可用 **長除法** 實作：從最高位元開始，逐位嘗試將除數減去被除數，成功則商位設為 1，否則設為 0。

擬代碼：

```
function int divide(int x, int y) {
    var int quotient;
    var int remainder;
    var int i;
    let quotient = 0;
    let remainder = 0;
    let i = 15;
    while (i >= 0) {
        let remainder = (remainder << 1) | ((x >> i) & 1);
        if (remainder >= y) {
            let remainder = remainder - y;
            let quotient = quotient | (1 << i);
        }
        let i = i - 1;
    }
    return quotient;
}
```

注意事項：
- 除數為 0 時需回傳錯誤碼或特殊值（由 `Sys.error` 處理）。
- 需處理兩補數號位，與乘法同樣先記錄符號再以絕對值計算。

### 4.3 Math.sqrt — 牛頓法與二分搜尋

求整數平方根可採用：
1. **二分搜尋**：在 0 … x 之間二分，找到最大的 mid 使得 mid × mid ≤ x。
2. **牛頓法 (Newton-Raphson)**：從初始猜測值開始反覆逼近，公式為 `next = (current + x / current) / 2`，直到收斂。

牛頓法收斂較快，但需處理整數除法與終止條件；二分搜尋較直觀，適合教學示範。

### 4.4 Memory.alloc — 堆積 (Heap) 連結串列

`Memory.alloc` 需從 RAM 中尋找一個連續的可用區塊。簡單做法是維護一個 **空閒區塊串列 (free list)**，每個區塊記錄起始位址與大小。

分配流程：
1. 遍歷空閒串列，尋找大小 ≥ 要求 size 的第一個區塊 (First Fit)。
2. 若區塊大小 > size，將區塊分割：前 `size` 個字元分配給使用者，其餘回歸空閒串列。
3. 回傳分配區塊的基址。

釋放流程 (`deAlloc`)：
1. 將釋放的區塊重新加入空閒串列。
2. 可選地與鄰近的空閒區塊合併，以減少碎片化。

---

## 5. 教學延伸：記憶體配置圖

Hack RAM 共 32,768 個字元 (0 … 32767)，以下為典型的記憶體佈局：

```
位址範圍      用途
───────────────────────────────────────────
0x0000-0x0007  虛擬暫存器 (SP, LCL, ARG, THIS, THAT)
0x0008-0x000F  作業系統靜態變數
0x0010-0x1FFF  Jack 程式靜態變數、陣列、物件
0x2000-0x3FFF  堆疊 (Stack) 與呼叫桟 (Call Frames)
0x4000-0x5FFF  螢幕記憶體映射 (8192 個字元 = 512×256 像素，1 bit/pixel)
0x6000-0x6001  鍵盤記憶體映射 (0x6000 = 目前按鍵)
───────────────────────────────────────────
```

說明：
- **螢幕映射**：每個 16 位元字元代表 16 個像素，螢幕共 8192 字元 (0x4000 … 0x5FFF)。`Screen.drawPixel` 最終是透過 `poke` 寫入對應位址的對應位元。
- **鍵盤映射**：`Keyboard` 模組透過 `peek(0x6000)` 讀取目前按鍵。
- **堆疊**：VM Emulator 以 `SP` 指向堆疊頂端，函式呼叫與返回透過 `call`/`function`/`return` 指令管理。

---

## 6. 教學延伸：系統呼叫約定 (ABI) 實例

以下以 `Math.multiply(3, 4)` 為例，說明 Jack 原始碼如何逐層轉譯為 VM 與 Hack CPU 指令。

### 6.1 Jack 原始碼

```jack
let z = Math.multiply(3, 4);
```

### 6.2 編譯後的 VM 碼

```vm
push constant 3
push constant 4
call Math.multiply 2
pop local 0      // 假設 z 為區域變數，索引 0
```

### 6.3 VM Emulator 執行時的堆疊變化

```
執行前堆疊頂端: SP = 256 (範例)
push constant 3  → 堆疊: [..., 3], SP = 257
push constant 4  → 堆疊: [..., 3, 4], SP = 258
call Math.multiply 2
   │ 保存呼叫者桟 (return address, LCL, ARG, THIS, THAT)
   │ 重設 ARG = SP - 5 - 2 (2 為引數個數)
   │ 重設 LCL = SP
   │ 跳轉到 Math.multiply 函式入口
Math.multiply 執行完畢後，回傳值 12 置於堆疊頂端
pop local 0      → 將 12 寫入區域變數 z
```

### 6.4 系統呼叫的關鍵特性

| 特性 | 說明 |
|------|------|
| 引數傳遞 | 透過 VM 堆疊，由呼叫者在 `call` 前壓入引數 |
| 回傳值 | 被呼叫函式將結果壓回堆疊頂端，由呼叫者 `pop` 取用 |
| 桟隔離 | `call` 指令自動保存與恢復呼叫者的桟桟桟 (LCL, ARG, THIS, THAT) |
| 與硬體脫鉤 | Jack 程式無需知道鍵盤位址 0x6000，只需呼叫 `Keyboard.readChar()` |

---

## 7. 教學延伸：字元渲染管線

文字顯示從 Jack 程式呼叫到螢幕發光，經過以下完整資料流：

```
printString("A")
        │
        ▼
┌─────────────────────────────────────┐
│ Output.printString(String s)        │
│   逐字元呼叫 printChar(c)           │
└─────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────┐
│ Output.printChar(char c)            │
│   1. map = getMap(c)                │  ← 查閱 charMaps[c] (11 個字元的點陣)
│   2. 對 map[0..10] 逐行處理         │
│   3. 對每一行的 8 個位元，若為 1    │
│      則呼叫 Screen.drawPixel(x, y)  │
└─────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────┐
│ Screen.drawPixel(int x, int y)      │
│   1. 計算螢幕記憶體位址             │
│      base = 0x4000 + (y / 16) * 32 + x / 16
│      bit  = 15 - (x % 16)           │
│   2. 根據 setColor 的顏色           │
│      將 RAM[base] 的對應位元設為 1/0│
└─────────────────────────────────────┘
        │
        ▼
   Hack CPU 寫入 RAM → 螢幕硬體掃描 → 像素發光
```

### 7.1 點陣字型結構

每個字元由 11 行組成，每行一個 16 位元整數，但只使用低 8 位元代表 8 個像素寬度。例如字元 `'A'` (ASCII 65) 的點陣如下（擬示意）：

```
row 0: 0 0 0 1 1 1 0 0
row 1: 0 0 1 0 0 1 0 0
row 2: 0 1 0 0 0 0 1 0
row 3: 0 1 0 0 0 0 1 0
row 4: 0 1 1 1 1 1 1 0
row 5: 1 0 0 0 0 0 0 1
row 6: 1 0 0 0 0 0 0 1
...
row 10:0 0 0 0 0 0 0 0   // 間距行
```

### 7.2 游標與邊界處理

- 游標位置以 (列, 欄) 表示，列範圍 0 … 22，欄範圍 0 … 63。
- `printChar` 顯示後游標右移；若超過 63，自動換行 (`println`)。
- 列超過 22 時，可選擇捲動螢幕或停止輸出（由實作決定）。
- `backSpace` 將游標左移一欄並清除該處字元（繪製黑方塊或背景色）。

---

## 8. 教學延伸：執行追蹤範例

以下以一段簡單 Jack 程式為例，逐層說明作業系統如何協作執行。

### 8.1 Jack 範例程式

```jack
class Main {
    function void main() {
        var int a;
        var int b;
        var int c;
        do Keyboard.readInt("Enter a: ");
        let a = ...;           // 簡化：假設已取得輸入
        do Keyboard.readInt("Enter b: ");
        let b = ...;
        let c = a * b;         // 編譯器轉換為 Math.multiply(a, b)
        do Output.printInt(c);
        do Output.println();
        do Sys.halt();
    }
}
```

### 8.2 執行時序

| 步驟 | Jack 語句 | 對應 OS 函式 | VM 指令 | 說明 |
|------|-----------|--------------|---------|------|
| 1 | `Keyboard.readInt("...")` | `Keyboard.readInt` | `call Keyboard.readInt 1` | 顯示訊息，等待鍵盤輸入整數 |
| 2 | `let a = ...` | — | `pop local 0` | 將輸入值存入區域變數 a |
| 3 | `let c = a * b` | `Math.multiply` | `call Math.multiply 2` | 呼叫 OS 乘法，結果回傳至堆疊 |
| 4 | `Output.printInt(c)` | `Output.printInt` | `call Output.printInt 1` | 將整數轉為字串並逐字元顯示 |
| 5 | `Output.println()` | `Output.println` | `call Output.println 0` | 游標移至下一列 |
| 6 | `Sys.halt()` | `Sys.halt` | `call Sys.halt 0` | 終止程式 |

### 8.3 鍵盤輸入細節追蹤

當使用者按下 `5` 並按 Enter：
1. `Keyboard.readChar()` 偵測鍵盤記憶體 (0x6000) 變化，回傳 ASCII 53 (`'5'`)。
2. `Output.printChar('5')` 將 `'5'` 繪製至螢幕，游標右移。
3. 使用者按下 Enter (ASCII 128 / `String.newLine()`)，`readLine` 偵測並結束輸入。
4. `String.intValue()` 解析字元序列為整數值，回傳給呼叫者。

---

## 9. 教學延伸：除錯與測試指南

### 9.1 各模組測試重點

| 模組 | 測試項目 | 常見錯誤 |
|------|----------|----------|
| `Math` | 正負數乘除、除以零、開方邊界 | 溢出、號位錯誤、除以零未處理 |
| `Memory` | 連續分配與釋放、大區塊分配 | 記憶體碎片、重複釋放、越界存取 |
| `Screen` | 邊界像素 (0,0)、(255,511)、顏色切換 | 座標計算錯誤、顏色反轉 |
| `Output` | 長字串換行、退格、非列印字元 | 游標越界、字元點陣索引錯誤 |
| `Keyboard` | 快速連續按鍵、退格處理 | 未正確偵測按鍵放開、回聲重複 |
| `String` | 空字串、最大長度、整數轉換 | 緩衝區溢出、未正確結束字串 |

### 9.2 除錯技巧

1. **Sys.error**：在關鍵函式入口加入 `Sys.error(code)`，藉由錯誤碼定位失敗點。
2. **Output.printInt**：將變數值印至螢幕，觀察執行中間狀態。
3. **Memory.peek/poke**：直接檢查 RAM 特定位址，驗證分配與釋放是否正確。
4. **VM Emulator 單步執行**：逐條 VM 指令觀察堆疊與區域變數變化。

### 9.3 測試資料夾說明

`projects/12/` 下各模組皆附有對應的 `XxxTest/` 資料夾，包含測試用 `.jack` 與 `.vm` 檔案，可在 VM Emulator 中載入執行以驗證各模組正確性。

---

## 10. 教學延伸：與通用作業系統的對照

| 特性 | Hack 作業系統 (nand2tetris Ch.12) | 通用作業系統 (Linux / Windows 等) |
|------|-----------------------------------|-----------------------------------|
| 架構 | 函式庫式 OS，無核心與使用者態區隔 | 核心 (Kernel) 與使用者態分離 |
| 行程排程 | 無，單一程式執行 | 多工、時分輪替、優先級排程 |
| 記憶體管理 | 簡單堆積分配，無記憶體保護 | 虛擬記憶體、分頁、位址空間隔離 |
| 檔案系統 | 無 | 支援檔案、目錄、儲存裝置抽象 |
| 裝置驅動 | 直接記憶體映射 I/O (鍵盤、螢幕) | 裝置驅動程式、中斷處理 |
| 系統呼叫 | Jack 函式呼叫 (編譯器自動轉譯) | 系統呼叫指令 (syscall) 與中斷 |
| 教學目標 | 理解軟硬體介面與編譯器協作 | 生產環境效能、安全性、多使用者支援 |

Hack OS 的簡化設計刻意去除複雜的行程與記憶體管理，使學生能聚焦於 **編譯器如何將高階語言轉譯為底層指令**，以及 **作業系統如何抽象硬體提供服務**，這正是 nand2tetris「從 Nand 到 Tetris」的核心理念。

---

## 11. 建置與執行步驟

1. **準備工具**：確認 `nand2tetris/tools/` 已編譯 Jack 編譯器 (JackCompiler) 與 VM Emulator。
2. **編譯作業系統**：使用 Jack 編譯器將 `projects/12/*.jack` 編譯為對應的 `.vm` 檔案。
3. **編譯使用者程式**：將撰寫好的 Jack 應用程式 (`.jack`) 同樣編譯為 `.vm`。
4. **載入 VM Emulator**：在 VM Emulator 中載入使用者程式的 `.vm` 與作業系統的 `.vm`。
5. **執行**：啟動 VM Emulator，觀察作業系統初始化 (`Sys.init`) 與使用者程式執行結果。

> **注意**：本 repo 中 `projects/12/*.jack` 目前為 **stub 骨架** (函式體為空)，尚未填入實作邏輯。執行前需先完成各函式的 Jack 實作，否則程式將無法正確運作。

---

## 12. 限制與已知問題

- **無多工與行程排程**：一次只能執行單一 Jack 程式。
- **無檔案系統**：不支援檔案讀寫、目錄管理或儲存裝置抽象。
- **無記憶體保護**：所有程式共享同一個 32K RAM 位址空間。
- **Stub 狀態**：現有原始碼僅為類別宣告與函式簽名，函式體尚未實作，需依 nand2tetris 規格補充邏輯。
- **固定解析度**：螢幕與文字格線尺寸固定，無法動態調整。

---

## 13. 參考資料

- [The Elements of Computing Systems (nand2tetris) 第 12 章：作業系統](https://www.nand2tetris.org/)
- [GitHub: ccc115a/co – nand2tetris/12](https://github.com/ccc115a/co/tree/main/nand2tetris/12)
- [Google Drive: 作業系統規格參考](https://drive.google.com/file/d/137PiYjt4CAZ3ROWiD0DJ8XMUbMM0_VHR/view)
- `nand2tetris/tools/`：Jack 編譯器與 VM Emulator 原始碼

---

*本 README 為課程作業規劃與設計說明文件，含完整的教學延伸內容，說明設計意圖與運作原理，並不包含最終可執行的作業系統實作。*