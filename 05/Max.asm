// File name: projects/05/Max.asm
// 功能: R2 = max(R0, R1) (R0,R1,R2 就是 RAM[0],RAM[1],RAM[2])
// 對應測試: ComputerMax.tst + Max.hack
// 用法: 執行前先在 R0 和 R1 放兩個數字，程式會把較大者存到 R2
// 原理: 算 D = R0 - R1，若 D > 0 表示 R0 大，否則 R1 大(相等時取 R1也對)

// D = R0 - R1
@R0
D=M          // D = RAM[0]
@R1
D=D-M        // D = R0 - R1
// 若 D > 0 跳到 ITSR0
@ITSR0
D;JGT        // D>0 表示 R0>R1，跳去取 R0
// R1 比較大(或相等)的情況
@R1
D=M          // D = R1
@OUTPUT_D
0;JMP        // 跳過取 R0，直接去輸出
(ITSR0)      // R0 比較大的情況
@R0
D=M          // D = R0
(OUTPUT_D)   // 輸出 D
@R2
M=D          // R2 = D = max(R0,R1)
(END)        // 結束停住
@END
0;JMP        // 無窮迴圈，避免跑到別的記憶體
