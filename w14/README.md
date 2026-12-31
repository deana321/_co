# nand2tetris 作業系統 (Project 12) — 設計與運作說明書

本目錄包含 Hack 電腦的 **Jack 作業系統 (Jack OS)** 原始碼，以 Jack 語言編寫。該作業系統為 Jack 編譯器與應用程式提供底層系統服務，涵蓋記憶體管理、螢幕顯示、鍵盤輸入、數學運算、字串與陣列操作等功能，是 Nand to Tetris 軟體階層（Part II）的頂端模組。

本說明書將逐一說明每個 `.jack` 類別的設計、運作原理、函數介面與實作演算法，並提供完整的編譯與執行流程。

---

## 1. 軟體階層與定位

在 Nand to Tetris 課程中，作業系統位於軟體階層的最上方，直接為應用程式（Jack 語言撰寫）提供服務：

```
應用程式 (Jack)
    │
    ▼
Jack 編譯器 → VM 程式碼
    │
    ▼
VM 轉譯器 → Hack 組合語言 (.asm)
    │
    ▼
Hack 組譯器 → 二進位機器碼 (.hack)
    │
    ▼
CPU Emulator / 實體 Hack 硬體
```

Jack 作業系統本身也是以 Jack 撰寫，經過相同的編譯鏈後，與應用程式一起載入執行。它隱藏了硬體的低階細節（RAM 位址、螢幕記憶體映射、鍵盤暫存器等），讓應用程式透過簡單的函數呼叫即可使用系統服務。

---

## 2. 檔案總覽

本資料夾包含 8 個 Jack 類別檔案，以及對應的測試資料夾：

| 檔案 | 類別性質 | 主要職責 | 關鍵函數 |
|------|----------|----------|----------|
| `Sys.jack` | 系統服務 | OS 初始化、開機流程、程式暫停、錯誤處理 | `init`, `halt`, `wait`, `error` |
| `Memory.jack` | 記憶體管理 | 直接存取 RAM、堆積配置與回收 | `peek`, `poke`, `alloc`, `deAlloc` |
| `Screen.jack` | 圖形顯示 | 像素級繪圖、線條、矩形、圓形 | `clearScreen`, `setColor`, `drawPixel`, `drawLine`, `drawRectangle`, `drawCircle` |
| `Keyboard.jack` | 鍵盤輸入 | 鍵盤記憶體映射、字元/行/整數讀取 | `keyPressed`, `readChar`, `readLine`, `readInt` |
| `Array.jack` | 抽象資料類型 | 動態陣列配置與釋放 | `new`, `dispose` |
| `Math.jack` | 數學函式庫 | 乘除法、開根號、最大/最小、絕對值 | `multiply`, `divide`, `sqrt`, `abs`, `min`, `max` |
| `Output.jack` | 文字輸出 | 固定字型文字渲染、游標控制 | `init`, `moveCursor`, `printChar`, `printString`, `printInt`, `println`, `backSpace` |
| `String.jack` | 抽象資料類型 | 可變長度字串、字串↔整數轉換 | `new`, `dispose`, `length`, `charAt`, `setCharAt`, `appendChar`, `eraseLastChar`, `intValue`, `setInt` |

每個類別皆伴隨對應的 `XxxTest/` 測試資料夾（含 `.tst` 與 `.cmp` 比對檔）。

---

## 3. 整體架構圖

### 3.1 各模組依賴關係

```mermaid
graph TD
    Sys --> Memory
    Sys --> Math
    Sys --> Screen
    Sys --> Output
    Sys --> Keyboard
    Memory --> Array
    Memory --> String
    Screen --> Memory
    Output --> Screen
    Keyboard --> Memory
    Keyboard --> Output
    Math --> Memory
    Application --> Sys
    Application --> Memory
    Application --> Screen
    Application --> Keyboard
    Application --> Output
    Application --> Math
    Application --> String
    Application --> Array
```

### 3.2 編譯與執行流程

```mermaid
flowchart TD
    A[Jack 原始碼 .jack] --> B[Jack 編譯器]
    B --> C[VM 程式碼 .vm]
    C --> D[VM 轉譯器]
    D --> E[Hack 組合語言 .asm]
    E --> F[Hack 組譯器]
    F --> G[二進位機器碼 .hack]
    G --> H[CPU Emulator / VM Emulator 執行]
```

---

## 4. 各模組詳細設計與運作原理

### 4.1 Math.jack — 數學函式庫

`Math` 類別提供 Jack 編譯器在偵測到 `*` 與 `/` 運算子時會自動呼叫的運算，以及其他常用數學函數。所有運算皆基於 **16 位元兩補數整數**，時間複雜度為 O(n)（n 為位元數，Hack 中 n=16，因此實際上可視為 O(1)）。

#### 靜態變數
- `static int n`：用於表示二補數整數的位元數（16）。
- `static Array powersOfTwo`：儲存 `2^0, 2^1, ..., 2^(n-1)`，用於快速取得位元值。

#### 函數說明

| 函數 | 說明 |
|------|------|
| `init()` | 初始化 `powersOfTwo` 陣列，填入 2 的次方。 |
| `multiply(int x, int y)` | 回傳 `x * y`。Jack 編譯器偵測到 `*` 運算子時會轉譯為呼叫此函數。 |
| `divide(int x, int y)` | 回傳 `x / y` 的整數商。Jack 編譯器偵測到 `/` 運算子時會轉譯為呼叫此函數。 |
| `sqrt(int x)` | 回傳 `x` 的整數平方根（無條件捨去）。 |
| `abs(int x)` | 回傳 `x` 的絕對值。 |
| `min(int a, int b)` | 回傳較小值。 |
| `max(int a, int b)` | 回傳較大值。 |

#### 乘法演算法（長乘法）

為了避免 O(y) 的重複加法（當 y 很大時極慢），`Math.multiply` 採用 **長乘法（Shift-and-add）**，時間複雜度為 O(n) 次加法運算：

```
multiply(x, y):
    sum = 0
    xShifted = x
    for i = 0 ... n - 1 do
        if (i'th bit of y == 1)
            sum = sum + xShifted
        xShifted = xShifted * 2
    return sum
```

範例：27 × 9 = 243

```
  11011  (27)
× 01001  (9)
-------
  11011
 00000
00000
00000
11011
-------
11110011  (243)
```

**有符號數處理**：若輸入為兩補數值，演算法可直接運作；溢出時結果會 modulo 2^n（正確的 16 位元包覆行為）。

**位元擷取優化**：建議在 `Math.init` 中建立 `powersOfTwo` 靜態陣列，透過陣列查表而非位移運算來判斷第 i 個位元是否為 1。

#### 除法演算法（長除法）

`Math.divide` 採用 **遞迴長除法**，基於 `x / y = 2 * (x / 2y)` 的觀念，時間複雜度為 O(log x)：

```
divide(x, y):
    if (y > x) return 0
    q = divide(x, 2 * y)
    if ((x - 2 * q * y) < y)
        return 2 * q
    else
        return 2 * q + 1
```

範例：175 / 3 = 58 餘 1

```
5 8
1 7 5 ÷ 3
1 5 0  (3 × 50)
---
2 5
2 4  (3 × 8)
---
1
```

**有符號數處理**：先除 `|x| / |y|`，再根據正負號設定商的符號。  
**溢出檢測**：當 `y` 變為負數時表示溢出，修改首句為 `if (y > x) or (y < 0) return 0`。

#### 開根號演算法（二分搜索）

`Math.sqrt` 利用平方函數單調遞增的性質，在 `[0, 2^(n/2)-1]` 範圍內進行二分搜索：

```
sqrt(x):
    y = 0
    for j = n/2 - 1 ... 0 do
        if ((y + 2^j)^2 <= x)
            y = y + 2^j
    return y
```

為避免 `(y + 2^j)^2` 溢出，條件改為：
```
(y + 2^j)^2 <= x  AND  (y + 2^j) > 0
```

---

### 4.2 Memory.jack — 記憶體管理

Hack RAM 共有 **32,768 個字（words）**，每字 **16 位元**。記憶體配置如下：

```
0       256       2048      16384     24576     32767
+--------+--------+---------+---------+---------+
| Stack  |        | Heap    | Screen  | Keyboard| ...
| (0-255)| (256-2047)| (2048-16383)| (16384-24575)| (24576)|
+--------+--------+---------+---------+---------+
```

#### 函數說明

| 函數 | 說明 |
|------|------|
| `peek(int address)` | 回傳指定 RAM 位址的值（`RAM[address]`）。 |
| `poke(int address, int value)` | 將值寫入指定 RAM 位址。 |
| `alloc(int size)` | 從堆積中配置大小為 `size` 的記憶體區塊，回傳基址。 |
| `deAlloc(Array o)` | 回收指定物件所佔記憶體，供未來配置重複使用。 |

#### peek / poke 實作

利用 Jack 語言的 **弱型別特性**，在 `Memory.init()` 中建立一個靜態陣列 `ram`，並執行 `let ram = 0`。此後存取 `ram[addr]` 會編譯為直接存取 `RAM[0 + addr]`，因此 `peek` 與 `poke` 可透過陣列存取直接實作：

```jack
function int peek(int address) {
    return ram[address];
}

function void poke(int address, int value) {
    let ram[address] = value;
}
```

#### 堆積管理（alloc / deAlloc）

**簡單實作**：
```
init:     heap = 2048, freeList = heap
alloc(n): block = freeList; freeList = freeList + n; return block
deAlloc:  do nothing（不回收，適合短期程式）
```

**完整實作**：使用 **連結串列 freeList** 管理可用記憶體區段：
- 每個區段記錄 `next`（下一個區段位址）與 `size`（區段大小），儲存在堆積陣列本身。
- `alloc(size)`：搜尋 freeList，使用 **First Fit**（第一個符合）或 **Best Fit**（最小符合），找到 `segment.size >= size + 2` 的區段（額外 2 字存放 overhead），切割出區塊並回傳資料區基址。
- `deAlloc(object)`：將區塊附加到 freeList 尾端。
- 隨著配置與回收，freeList 會產生 **碎片化**，可定期執行 **Defragmentation**（記憶體整理）合併鄰近空閒區段。

---

### 4.3 Screen.jack — 圖形顯示

Hack 實體螢幕為 **512 列（rows）× 256 像素（columns）**，左上角為 `(0,0)`。螢幕記憶體映射到 RAM 位址 **16384–24575**（共 8K = 8192 字，每字 16 位元，可表示 16 個像素）。

#### 函數說明

| 函數 | 說明 |
|------|------|
| `init()` | 初始化螢幕。 |
| `clearScreen()` | 清除整個螢幕。 |
| `setColor(boolean b)` | 設定目前繪圖顏色（`true` = 黑，`false` = 白）。 |
| `drawPixel(int x, int y)` | 繪製單一像素 `(x,y)`。 |
| `drawLine(int x1, int y1, int x2, int y2)` | 繪製從 `(x1,y1)` 到 `(x2,y2)` 的線段。 |
| `drawRectangle(int x1, int y1, int x2, int y2)` | 繪製填充矩形。 |
| `drawCircle(int x, int y, int r)` | 繪製半徑 `r`（`r <= 181`）的填充圓形。 |

#### drawPixel 位址計算

每個 RAM 字儲存 16 個像素。像素 `(x, y)` 對應的記憶體位址與位元為：

```
address = 32 * y + x / 16
bit     = x % 16   (0 為最左邊)
value   = Memory.peek(16384 + address)
```

然後將第 `bit` 個位元設為目前顏色，再透過 `Memory.poke` 寫回。

#### drawLine — Bresenham 風格線段繪製

為了在僅支援加減法的環境中高效繪製線段，採用 **誤差項（diff）優化演算法**，先假設線段朝 **東北方向**（`x2 >= x1` 且 `y2 <= y1`，即向右上延伸），再擴展到四個方向，並將水平與垂直線視為特例：

```
drawLine(x1, y1, x2, y2):
    dx = x2 - x1; dy = y2 - y1
    a = 0; b = 0; diff = 0
    while ((a <= dx) and (b <= dy))
        drawPixel(x + a, y + b)
        if (diff < 0) { a++; diff += dy; }
        else { b++; diff -= dx; }
```

推導：原始條件 `b/a > dy/dx` 等價於 `a*dy < b*dx`，定義 `diff = a*dy - b*dx`：
- 當 `a++` 時，`diff` 增加 `dy`
- 當 `b++` 時，`diff` 減少 `dx`

整個演算法僅涉及 **加法與減法**，螢幕尺寸固定，實際上為 O(1)。

#### drawCircle — 掃描線法

圓形繪製透過掃描線實作：對每個 `dy` 從 `-r` 到 `r`，計算該水平線與圓的交點 `x1` 與 `x2`，再呼叫 `drawLine` 填充：

```
x1 = x - sqrt(r^2 - dy^2)
x2 = x + sqrt(r^2 - dy^2)
drawLine(x1, y + dy, x2, y + dy)
```

為避免 `(y + 2^j)^2` 開根號時的溢出，規格限制 `r <= 181`。

---

### 4.4 Output.jack — 文字輸出

`Output` 建構於 `Screen` 之上，將 512×256 的像素網格抽象化為 **23 列 × 64 欄**的文字網格，頂左字元位置為 `(0,0)`。

#### 字型設計
- 每個字元佔用固定 **11 高 × 8 寬** 的像素框（frame），其中包含 2 個右側空白欄與 1 個底部空白列，用於字元間距。
- 所有字元位圖儲存在靜態陣列 `charMaps[127]`，每個元素是一個長度為 11 的 `Array`，代表該字元的 11 行位圖。
- 索引 `0` 保留為黑方塊，用於顯示不可列印字元。

#### 函數說明

| 函數 | 說明 |
|------|------|
| `init()` | 初始化螢幕，將游標定位到左上角。 |
| `initMap()` | 建立 `charMaps`，為每個字元代碼（32–126）載入位圖，並設定索引 0 為黑方塊。 |
| `moveCursor(int i, int j)` | 將游標移動到第 `i` 行第 `j` 欄，並擦除該處原有字元。 |
| `printChar(char c)` | 在游標位置顯示字元 `c`，游標向右前進一欄。 |
| `printString(String s)` | 從游標位置顯示整個字串。 |
| `printInt(int i)` | 從游標位置顯示整數 `i`。 |
| `println()` | 將游標移動到下一行開頭。 |
| `backSpace()` | 游標向左移動一欄。 |

#### 游標行為
- 遇到 `newLine`（128）：游標移至下一行開頭。
- 遇到 `backSpace`（129）：游標向左移動一欄。
- 其他字元：顯示該字元位圖，游標向右前進一欄。

---

### 4.5 Keyboard.jack — 鍵盤輸入

Hack 電腦的鍵盤透過 **記憶體映射 I/O** 存取，鍵盤暫存器位於 **RAM[24576]**。

#### 鍵盤記憶體映射運作
- 當有鍵被按下時，`RAM[24576]` 會被設為該鍵的字符碼。
- 當沒有鍵被按下時，`RAM[24576]` 為 `0`。

#### 字符碼表（部分）

| 字元 | 碼 | 字元 | 碼 | 特殊鍵 | 碼 |
|------|----|------|----|--------|----|
| space | 32 | 0 | 48 | newline | 128 |
| ! | 33 | 1 | 49 | backspace | 129 |
| A-Z | 65-90 | a-z | 97-122 | left arrow | 130 |
| ... | ... | ... | ... | up arrow | 131 |
| | | | | right arrow | 132 |
| | | | | down arrow | 133 |
| | | | | esc | 140 |
| | | | | F1-F12 | 141-152 |

#### 函數說明

| 函數 | 說明 |
|------|------|
| `keyPressed()` | 偵測目前按下的鍵，回傳字符碼；無則回傳 `0`。 |
| `readChar()` | 等待按鍵並釋放，將字元回顯到螢幕，回傳字符碼。 |
| `readLine(String message)` | 顯示訊息，讀取一行文字直到換行，處理退格，回傳 `String`。 |
| `readInt(String message)` | 顯示訊息，讀取整數直到遇到非數字字元，回傳 `int`。 |

#### readChar 演算法
```
readChar():
    顯示游標
    while (keyPressed() == 0): do nothing   // 等待按鍵
    c = keyPressed()
    while (keyPressed() != 0): do nothing   // 等待釋放鍵
    在游標位置顯示 c
    將游標向右前進一欄
    return c
```

#### readLine 演算法
```
readLine(message):
    str = 空字串
    repeat
        c = readChar()
        if (c == newLine): 顯示換行; return str
        else if (c == backSpace): 移除 str 最後一字元; Output.backSpace()
        else: str = str.appendChar(c)
```

---

### 4.6 String.jack — 字串類別

`String` 是 Jack 語言中的可變長度字串類別，內部以陣列儲存字元，並委託 `Memory` 進行記憶體配置。

#### 函數說明

| 函數/方法 | 說明 |
|-----------|------|
| `constructor String new(int maxLength)` | 建立一個最大長度為 `maxLength`、目前長度為 0 的空字串。 |
| `method void dispose()` | 釋放該字串所佔記憶體。 |
| `method int length()` | 回傳目前字串長度。 |
| `method char charAt(int j)` | 回傳第 `j` 個字元。 |
| `method void setCharAt(int j, char c)` | 設定第 `j` 個字元為 `c`。 |
| `method String appendChar(char c)` | 將 `c` 附加到字串末端，回傳該字串。 |
| `method void eraseLastChar()` | 刪除最後一個字元。 |
| `method int intValue()` | 將字串解讀為整數（直到遇到非數字字元）。 |
| `method void setInt(int val)` | 將整數 `val` 轉換為字串表示。 |
| `static char newLine()` | 回傳換行字元（128）。 |
| `static char backSpace()` | 回傳退格字元（129）。 |
| `static char doubleQuote()` | 回傳雙引號字元（34）。 |

#### 字串↔整數演算法

**字串轉整數（string2Int）**：假設 `str[0]` 為最高位數字：
```
val = 0
for i = 0 ... str.length - 1 do
    d = str[i] 的整數值
    val = val * 10 + d
return val
```

**整數轉字串（int2String）**：遞迴處理，從最低位開始：
```
int2String(val):
    lastDigit = val % 10
    c = 代表 lastDigit 的字元
    if (val < 10) return c (作為字串)
    else return int2String(val / 10).appendChar(c)
```

---

### 4.7 Array.jack — 陣列類別

在 Jack 語言中，所有陣列皆為 `Array` 類別的實例，陣列元素可儲存原始型別或任意物件型別，並透過 `arr[i]` 語法存取。

#### 函數說明

| 函數/方法 | 說明 |
|-----------|------|
| `function Array new(int size)` | 建立大小為 `size` 的新陣列，內部呼叫 `Memory.alloc(size)`。 |
| `method void dispose()` | 釋放陣列記憶體，內部呼叫 `Memory.deAlloc(this)`。 |

**注意**：`new` 必須實作為 `function` 而非 `constructor`；`dispose` 委託給 `Memory.deAlloc` 回收。

---

### 4.8 Sys.jack — 系統服務與開機

`Sys` 提供最基礎的作業系統服務，並負責 **開機流程（Bootstrapping）**。

#### 開機契約
1. **Hardware contract**：電腦重置後，從 `ROM[0]` 開始執行指令。
2. **VM contract**：在 `ROM[0]` 存放機器碼：`sp = 256; call Sys.init`。
3. **OS contract**：`Sys.init` 初始化所有 OS 類別，呼叫 `Main.main()`，最後呼叫 `Sys.halt()`。
4. **Jack contract**：應用程式執行從 `Main.main()` 開始。

#### 函數說明

| 函數 | 說明 |
|------|------|
| `init()` | 初始化所有 OS 類別（Memory, Math, Screen, Output, Keyboard 等），呼叫 `Main.main()`，然後 `halt()`。 |
| `halt()` | 中斷程式執行（實作為無限迴圈）。 |
| `wait(int duration)` | 等待約 `duration` 毫秒後回傳。 |
| `error(int errorCode)` | 顯示 `ERR<errorCode>`，然後中斷執行。 |

#### Sys.init 範例邏輯
```
function void init() {
    do Memory.init();
    do Math.init();
    do Screen.init();
    do Output.init();
    do Keyboard.init();
    do Main.main();
    do Sys.halt();
}
```

---

## 5. 程式碼範例

### 範例 1：直角三角形斜邊（來自講義）

```jack
class Main {
    function void main() {
        var int a;
        var int b;
        var int c;
        let a = Keyboard.readInt("Enter the length of side 1: ");
        let b = Keyboard.readInt("Enter the length of side 2: ");
        do Output.printString("The hypotenuse length is: ");
        do Output.printInt(Main.hypot(a, b));
        return;
    }
    function int hypot(int x, int y) {
        return Math.sqrt((x * x) + (y * y));
    }
}
```

此範例展示作業系統如何同時提供：
- 鍵盤輸入（`Keyboard.readInt`）
- 文字輸出（`Output.printString`, `Output.printInt`）
- 數學運算（`Math.sqrt`）

### 範例 2：Screen 測試（房子與太陽）

```jack
class Main {
    function void main() {
        do Screen.drawLine(0, 220, 511, 220);      // 基線
        do Screen.drawRectangle(280, 90, 410, 220); // 房子
        do Screen.setColor(false);
        do Screen.drawRectangle(350, 120, 390, 219); // 門
        do Screen.drawRectangle(292, 120, 332, 150); // 窗戶
        do Screen.setColor(true);
        do Screen.drawCircle(360, 170, 3);          // 門把手
        do Screen.drawLine(280, 90, 345, 35);       // 屋頂左
        do Screen.drawLine(345, 35, 410, 90);       // 屋頂右
        do Screen.drawCircle(140, 60, 30);          // 太陽
        return;
    }
}
```

---

## 6. 編譯與執行流程

### 6.1 開發工具鏈

1. **Jack 編譯器**：將 `.jack` 編譯為 `.vm`（VM 程式碼）。
2. **VM 轉譯器**：將 `.vm` 轉譯為 `.asm`（Hack 組合語言）。
3. **Hack 組譯器**：將 `.asm` 組譯為 `.hack`（二進位機器碼）。
4. **CPU Emulator**：載入 `.hack` 並模擬執行。

### 6.2 在 VM Emulator 中測試（模組化開發）

建議分步驟開發與測試各 OS 類別：

1. 將待實作的 `.jack`（例如 `Screen.jack`）與測試程式 `Main.jack` 放在同一資料夾。
2. 編譯該資料夾，產出 `.vm` 檔案。
3. 將資料夾載入 **VM Emulator** 執行。
4. 對 `Screen` 函數的呼叫將由你的實作提供；對其他 7 個 OS 類別的呼叫，則由內建的 `nand2tetris/tools/os/*.vm` 供應。

### 6.3 在 CPU Emulator 中測試（完整 OS）

1. 將已編譯的 8 個 `.vm` 檔案（你的 OS 實作）複製到應用程式資料夾（例如 `projects/11/Pong` 的副本）。
2. 使用 VM 轉譯器將資料夾轉譯為 `folderName.asm`。
3. 將 `folderName.asm` 載入 **CPU Emulator** 並執行。

### 6.4 最終測試（Pong）

```
1. 複製 nand2tetris/projects/11/Pong 資料夾。
2. 將你編譯好的 8 個 .vm 檔案（Math, Memory, Screen, Output, Keyboard, String, Array, Sys）放入該資料夾。
3. 在 VM Emulator 中載入並執行該資料夾。
```

---

## 7. 設計原理總結

### 7.1 抽象化
Jack 作業系統將硬體的低階細節（RAM 位址、螢幕位圖、鍵盤暫存器）封裝為簡單的函數介面，讓應用程式開發者無需關心硬體實作，即可進行輸入輸出、記憶體管理與圖形繪製。

### 7.2 16 位元兩補數
所有整數運算皆使用 16 位元兩補數表示。乘法與除法演算法在兩補數下可直接運作，溢出時結果會 modulo 2^16，即自動截斷為 16 位元。

### 7.3 時間複雜度
- 乘法：O(n) 次加法（n=16，實際上 O(1)）。
- 除法：O(log x) 遞迴長除法。
- 開根號：O(log x) 二分搜索。
- 線段繪製：僅使用加減法，螢幕尺寸固定，實際上 O(1)。

### 7.4 與真實作業系統的差異（缺失元件）
本 Jack OS 是教學用簡化版，與現代作業系統相比仍缺少：
- 檔案系統（File System）
- 多工 / 多執行緒（Multi-tasking / Multi-threading）
- 殼層 / 視窗管理（Shell / Windowing）
- 網路通訊（Networking）
- 安全性機制（Security）
- 特權模式（在 Hack 平台中，使用者程式與 OS 程式受到同等對待，沒有硬體層級的保護機制）

---

## 8. 參考資料

- [The Elements of Computing Systems, 2nd edition — Noam Nisan & Shimon Schocken, MIT Press](https://www.nand2tetris.org/)
- [Nand to Tetris Project 12 — Operating System](https://www.nand2tetris.org/project/12)
- [nand2tetris GitHub 組織](https://github.com/nand2tetris)
- 本課程 Chapter 12 講義投影片（Operating System）

---

> 本說明書僅供 `nand2tetris/projects/12/` 資料夾教學使用，如需實作各 `.jack` 類別，請參考對應的 `.tst` 與 `.cmp` 測試檔，並依序完成編譯與模擬驗證。

---

## 9. 課程總結：從 Compiler 到 Gate

本課程讓我理解，電腦不是只能使用而無法解釋的黑盒子，而是由多個抽象層逐步建立起來的系統。本資料夾中的 Jack OS 正好位於這條流程的上層，以下說明一段程式如何從高階語言一路變成硬體可以執行的訊號。

### 9.1 完整流程

```text
Jack 應用程式 / Jack OS
        |
        v
Jack Compiler
        |
        v
VM Code (.vm)
        |
        v
VM Translator
        |
        v
Hack Assembly (.asm)
        |
        v
Assembler
        |
        v
Hack Machine Code (.hack)
        |
        v
CPU、Memory 與 I/O
        |
        v
Register、ALU、Control Logic
        |
        v
基本邏輯元件與 Logic Gates
```

### 9.2 第一步：撰寫 Jack 程式與 OS

使用者可以用 Jack 撰寫應用程式，例如遊戲、繪圖程式或計算程式。本資料夾中的 `Memory.jack`、`Screen.jack`、`Keyboard.jack`、`Output.jack` 等檔案則組成 Jack OS，提供應用程式使用的系統服務。

Jack OS 將硬體細節包裝成函式。例如，應用程式呼叫 `Screen.drawPixel()` 時，不需要直接處理螢幕 RAM 的位址；呼叫 `Keyboard.keyPressed()` 時，也不需要直接讀取鍵盤暫存器。這就是作業系統提供的抽象化介面。

### 9.3 第二步：Jack Compiler

Jack Compiler 讀取 `.jack` 原始碼，將類別、變數、運算式、條件判斷、函式呼叫與回傳值轉換成 VM 指令：

```text
.jack -> .vm
```

Compiler 也會將部分高階運算轉換成 OS 函式呼叫。例如，Jack 中的乘法與除法會使用 `Math.multiply()` 和 `Math.divide()`。因此，Compiler 和 Jack OS 共同完成高階語言功能。

### 9.4 第三步：Virtual Machine

VM 是一台抽象的虛擬電腦，使用 stack 處理運算資料、函式參數、區域變數與回傳值。VM 指令比 Jack 低階，但仍然比真實 CPU 的指令容易理解。

VM 的重要指令包括：

- `push` 與 `pop`：在 stack 和記憶體之間搬移資料。
- `add`、`sub`、`and`、`or`：執行算術與邏輯運算。
- `label`、`goto`、`if-goto`：控制程式流程。
- `call`、`function`、`return`：實作函式呼叫與回傳。

VM 的存在讓 Jack Compiler 不必直接處理 Hack CPU 的每個細節，而由下一層的 VM Translator 負責轉換。

### 9.5 第四步：VM Translator

VM Translator 將每一條 VM 指令翻譯成 Hack Assembly：

```text
.vm -> .asm
```

例如，`push constant 7` 會被轉換成設定 A Register、將資料放入 D Register，再將資料寫入 stack 的多條組合語言指令。函式呼叫則需要建立新的 stack frame，保存返回位址、區域變數與參數。

這一步說明了高階的 stack 概念如何實際使用 Register 和 RAM 來完成。

### 9.6 第五步：Assembler 與機器碼

Assembler 將 Hack Assembly 轉換成 CPU 可以直接讀取的二進位機器碼：

```text
.asm -> .hack
```

Assembler 會處理符號、標籤、A 指令與 C 指令，最後產生只由 0 和 1 組成的指令。這些機器碼被載入 ROM 後，CPU 便能依照 Program Counter 的位置逐條執行。

### 9.7 第六步：Machine 的執行方式

Hack Machine 由 CPU、RAM、ROM、螢幕與鍵盤等部分組成。CPU 執行程式時會重複以下步驟：

1. **Fetch**：從 ROM 讀取目前 Program Counter 指向的指令。
2. **Decode**：解讀指令需要使用哪些資料與控制功能。
3. **Execute**：使用 ALU、Register 和 Memory 完成運算。
4. **Update**：更新 Register、RAM 與 Program Counter。

本資料夾的 OS 會透過記憶體映射 I/O 與硬體溝通。螢幕資料寫入對應的 RAM 位址後，螢幕會顯示相應像素；讀取鍵盤的記憶體位址則可以取得目前按下的按鍵。

### 9.8 第七步：Register、Memory 與 ALU

- **Register**：CPU 內部快速儲存資料的元件。Hack CPU 主要使用 A Register、D Register 和 Program Counter。
- **Memory**：儲存程式執行時的資料，例如 stack、區域變數、陣列、字串和 OS 使用的記憶體。
- **ALU**：Arithmetic Logic Unit，負責加法、減法、AND、OR、NOT，以及判斷結果是否為零或負數。
- **Control Logic**：根據指令內容決定 Register、ALU、Memory 與跳躍控制的行為。

例如，VM 的 `add` 最後會由 Hack CPU 的 ALU 執行加法，而運算結果會透過資料路徑寫回 stack。這表示高階語言中的一個運算，最後會對應到 CPU 中實際的資料傳輸與控制訊號。

### 9.9 第八步：從 CPU 元件到 Logic Gates

Register、Memory 和 ALU 也不是最底層的元件。它們是由更基本的數位邏輯電路組合而成：

```text
Nand Gate
    -> Not、And、Or、Xor
    -> Multiplexer、Adder、Bit、Register
    -> ALU、Memory、CPU
    -> Machine、OS、Compiler、Application
```

例如，多個 XOR、AND 和 OR Gate 可以組成 Full Adder；多個 1-bit Adder 串接後可以組成 16-bit Adder；再將加法器和邏輯運算電路組合，就能形成 ALU。Register 則使用能夠保存狀態的 Bit 元件組成，Memory 再由大量 Register 組合而成。

因此，最上層的 `Screen.drawPixel()`，最後會變成一連串的 Jack 呼叫、VM 指令、Assembly、機器碼、CPU 控制訊號，並由最底層的 Logic Gates 產生實際的 0 和 1。

### 9.10 我從這門課學到什麼

我學到軟體與硬體並不是互相分離的兩個領域，而是同一條系統鏈上的不同層次：

1. 應用程式和 OS 使用高階語言描述功能。
2. Compiler 將高階語言轉換成 VM Code。
3. VM Translator 將 VM Code 轉換成 Hack Assembly。
4. Assembler 將 Assembly 轉換成二進位機器碼。
5. CPU 使用 Register、Memory 和 ALU 執行機器碼。
6. ALU、Register 和 Memory 都是由數位邏輯電路組成。
7. 數位邏輯電路的最底層則是 Logic Gates。

透過本資料夾的 Jack OS，我也實際看到 OS 如何把 RAM 位址、螢幕位圖、鍵盤暫存器與記憶體管理等低階功能封裝成容易使用的 API。整門課的核心概念可以總結為：從最底層的 Gate 建立硬體，再透過硬體支援 Machine、OS 與 Compiler，最後讓使用者能夠撰寫並執行高階程式，完成從 **Compiler 到 Gate** 的完整理解。
