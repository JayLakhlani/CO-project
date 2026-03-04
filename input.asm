add t0 t1 t2
addi t1 t1 5
lw t0 0(sp)
sw t0 4(sp)
beq t0 t1 8
jal ra 16