;==============================================================================
; story VM: runs the bytecode made by tools/story.py
;==============================================================================
vm_start:
vm_restart:
        ld hl,st_start
vm_loop:
        ld a,(hl)
        inc hl
        push hl
        add a,a
        ld e,a
        ld d,0
        ld hl,op_table
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ex (sp),hl
        ret

op_table:
        dw op_restart, op_text, op_choice, op_fly, op_keygame, op_ending, op_goto, op_backdrop
        dw op_spiral, op_stars, op_titlecard, op_setvar, op_wait, op_music, op_sfx, op_title
        dw op_crawl

op_restart:
        jp vm_restart

op_text:
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ex de,hl
        call text_block
        pop hl
        jp vm_loop

op_goto:
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        jp vm_loop

op_backdrop:
        ld a,(hl)
        inc hl
        push hl
        call change_backdrop
        pop hl
        jp vm_loop

; fade the vortex out, swap the backdrop, fade back in
change_backdrop:
        ld (bd_next),a
        ld a,(pal_target)
        ld (bd_savet),a
        xor a
        ld (pal_target),a
        ld b,40
.w:     push bc
        call run_frame
        pop bc
        ld a,(pal_bright)
        or a
        jr z,.dark
        djnz .w
.dark:  ld a,(bd_next)
        call load_backdrop_now
        ld a,(bd_savet)
        ld (pal_target),a
        ret

op_spiral:
        ld a,(hl)
        inc hl
        ld (pal_target),a
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (pal_speed),de
        jp vm_loop

op_stars:
        ld a,(hl)
        inc hl
        ld (star_speed),a
        jp vm_loop

op_setvar:
        ld e,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld d,0
        push hl
        ld hl,vars
        add hl,de
        ld (hl),a
        pop hl
        jp vm_loop

op_wait:
        ld b,(hl)
        inc hl
        push hl
        call wait_frames
        pop hl
        jp vm_loop

op_music:
        ld a,(hl)
        inc hl
        push hl
        call music_start
        pop hl
        jp vm_loop

op_sfx:
        ld a,(hl)
        inc hl
        ld (sfx_req),a
        jp vm_loop
