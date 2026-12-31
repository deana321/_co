// This file is part of www.nand2tetris.org
// and the book "The Elements of Computing Systems"
// by Nisan and Schocken, MIT Press.
// File name: projects/4/Fill.asm

// Runs an infinite loop that listens to the keyboard input. 
// When a key is pressed (any key), the program blackens the screen,
// i.e. writes "black" in every pixel. When no key is pressed, 
// the screen should be cleared.

@SCREEN
D=A
@PTR
M=D
(LOOP)
@KBD
D=M
@BLACK
D;JNE
@VALUE
M=0
@DRAW
0;JMP
(BLACK)
@VALUE
M=-1
(DRAW)
@PTR
A=M
D=M
@VALUE
D=M
@PTR
A=M
M=D
@PTR
M=M+1
@PTR
D=M
@SCREEN
D=D-A
@8192
D=D-A
@LOOP
D;JEQ
@DRAW
0;JMP
