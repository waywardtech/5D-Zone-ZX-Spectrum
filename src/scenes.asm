;==============================================================================
; scenes: title, title cards, choices, flying-object carousel, endings
;==============================================================================

;------------------------------------------------------------------------------
; TITLE: "5D ZONE" letters waving in and out of the screen
;------------------------------------------------------------------------------
op_title:
        push hl
        ld hl,ui_for
        call print_page
        ld hl,ui_glasses
        call print_page
        ld hl,ui_space
        call print_page
        ld a,(found_count)
        or a
        call nz,show_found
        xor a
        ld (ti_t),a
        ld (ti_in),a
        ld (ti_exit),a
        ld hl,title_hook
        ld (frame_hook),hl
.w:     call run_frame
        ld a,(ti_in)
        cp 40
        jr c,.w
        ld a,(keys_new)
        and K_FIRE
        jr z,.w
        ld a,SFX_WHOOSH
        ld (sfx_req),a
        ld a,1
        ld (ti_exit),a
        ld b,26
        call wait_frames
        ld hl,0
        ld (frame_hook),hl
        call clear_everything
        pop hl
        jp vm_loop

title_letters:
        db SPR_G_5,38, SPR_G_D,72, SPR_G_Z,122, SPR_G_O,156, SPR_G_N,190, SPR_G_E,224

title_hook:
        ld hl,ti_t
        inc (hl)
        ld a,(ti_in)
        cp 64
        jr nc,.ind
        inc a
        ld (ti_in),a
.ind:   ld a,(ti_exit)
        or a
        jr z,.ne
        inc a
        ld (ti_exit),a
.ne:    xor a
        ld (ti_i),a
        ld hl,title_letters
.l:     ld a,(hl)
        inc hl
        ld (spr_id),a
        ld e,(hl)
        inc hl
        ld d,0
        ld (spr_x),de
        ld de,46
        ld (spr_y),de
        push hl
        ld a,(ti_i)
        ld d,a
        ld e,36
        mul d,e
        ld a,(ti_t)
        ld b,a
        add a,a
        add a,b
        add a,e
        call sin_a
        ld e,80
        call smul8
        add a,62
        ld c,a
        ld a,(ti_in)
        ld b,a
        ld a,64
        sub b
        ld b,a
        add a,a
        add a,b
        add a,c
        jr nc,.z1
        ld a,255
.z1:    ld c,a
        ld a,(ti_exit)
        add a,a
        add a,a
        add a,a
        ld b,a
        ld a,c
        sub b
        jr nc,.z2
        xor a
.z2:    call draw_sprite_z
        pop hl
        ld a,(ti_i)
        inc a
        ld (ti_i),a
        cp 6
        jr nz,.l
        ret

; "Stories found: n of 13"
show_found:
        ld hl,ui_found
        call print_page
        ld a,(ui_found+1)
        add a,15*8
        ld e,a
        ld a,(ui_found+2)
        ld d,a
        ld a,(found_count)
        ; fall through
; A = 0..99 at D=y E=x
print_num:
        ld c,'0'-1
.t:     inc c
        sub 10
        jr nc,.t
        add a,10+'0'
        push af
        ld a,c
        cp '0'
        jr z,.one
        push de
        call draw_char
        pop de
.one:   ld a,e                  ; units digit always in the second column
        add a,8
        ld e,a
        pop af
        jp draw_char

; A = ending index: remember it
mark_found:
        ld b,a
        inc b
        ld hl,1
        jr .s
.sh:    add hl,hl
.s:     djnz .sh
        ld de,(found_bits)
        ld a,l
        and e
        ld c,a
        ld a,h
        and d
        or c
        ret nz                  ; already found
        ld a,l
        or e
        ld e,a
        ld a,h
        or d
        ld d,a
        ld (found_bits),de
        ld hl,found_count
        inc (hl)
        ret

;------------------------------------------------------------------------------
; TITLECARD: big stereo text swoops out of the screen
;------------------------------------------------------------------------------
TC_TOP          equ 26
TC_ROWS         equ 80

op_titlecard:
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld (tc_hold),a
        push hl
        ld (tc_page),de
        ld a,SFX_WHOOSH
        ld (sfx_req),a
        ld hl,tc_disps
.s:     ld a,(hl)
        cp 0x80
        jr z,.held
        push hl
        call tc_draw
        call run_frame
        pop hl
        inc hl
        jr .s
.held:  ld a,(tc_hold)
        ld b,a
.h:     push bc
        call run_frame
        pop bc
        ld a,(keys_new)
        and K_FIRE
        jr nz,.out
        djnz .h
.out:   ld de,TC_TOP*256
        ld bc,TC_ROWS*256
        call clear_rect
        pop hl
        jp vm_loop

tc_disps:
        db -12,-8,-4,0,3,6,8,0x80

; A = disparity
tc_draw:
        ld (tc_d),a
        ld a,(bd_page)
        ld (cr_src),a
        ld a,PG_BG
        ld (cr_dst),a
        ld de,TC_TOP*256
        ld bc,TC_ROWS*256
        call copy_rect
        ld hl,(tc_page)
        ld a,(hl)
        inc hl
        ld b,a
.l:     push bc
        push hl
        ld a,(tc_d)
        call big_line
        pop hl
        inc hl
        inc hl
        inc hl
.f:     ld a,(hl)
        inc hl
        or a
        jr nz,.f
        pop bc
        djnz .l
        ld de,TC_TOP*256
        ld bc,TC_ROWS*256
        jp sync_rect

;------------------------------------------------------------------------------
; CHOICE: typed prompt, glowing 3D numbers, keys 1..n
;------------------------------------------------------------------------------
op_choice:
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld (ch_n),a
        ld (ch_opts),hl
        ex de,hl
.p:     call type_page
        ld a,(hl)
        or a
        jr z,.last
        push hl
        call wait_continue
        call clear_text
        pop hl
        jr .p
.last:  ld hl,ui_choose2
        ld a,(ch_n)
        cp 3
        jr c,.hint
        ld hl,ui_choose3
.hint:  call print_page
        ld hl,choice_hook
        ld (frame_hook),hl
.w:     call run_frame
        ld a,(keys_new)
        ld c,1
        bit 5,a
        jr nz,.sel
        ld c,2
        bit 6,a
        jr nz,.sel
        ld c,3
        bit 7,a
        jr nz,.sel
        jr .w
.sel:   ld a,(ch_n)
        cp c
        jr c,.w
        ld a,c
        ld (ch_sel),a
        ; the chosen digit starts from its place in the list
        dec a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,(ch_opts)
        add hl,de
        ld a,(hl)
        ld (ch_x),a
        inc hl
        ld a,(hl)
        ld (ch_y),a
        ld de,0
        ld bc,20*256
        call clear_rect
        ld a,SFX_SELECT
        ld (sfx_req),a
        xor a
        ld (ch_anim),a
        ld hl,choice_out_hook
        ld (frame_hook),hl
        ld b,22
        call wait_frames
        ld hl,0
        ld (frame_hook),hl
        call clear_text
        ld a,(ch_sel)
        dec a
        add a,a
        add a,a
        ld e,a
        ld d,0
        ld hl,(ch_opts)
        add hl,de
        inc hl
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        jp vm_loop

choice_hook:
        xor a
        ld (ch_i),a
        ld hl,(ch_opts)
.l:     ld e,(hl)
        inc hl
        ld d,0
        ld (spr_x),de
        ld e,(hl)
        inc hl
        ld (spr_y),de
        inc hl
        inc hl
        push hl
        ld a,(ch_i)
        add a,SPR_G_1
        ld (spr_id),a
        ld a,(ch_i)
        ld d,a
        ld e,85
        mul d,e
        ld a,(frames)
        add a,a
        add a,a
        add a,e
        call sin_a
        sra a
        sra a
        add a,70
        ld e,a
        ld d,0
        ld hl,dl_tab
        add hl,de
        ld a,(hl)
        ld (spr_dl),a
        ld hl,dr_tab
        add hl,de
        ld a,(hl)
        ld (spr_dr),a
        ld a,e
        cp 70
        ld a,4
        jr nc,.s
        inc a
.s:     ld (spr_size),a
        call draw_sprite
        pop hl
        ld a,(ch_i)
        inc a
        ld (ch_i),a
        ld b,a
        ld a,(ch_n)
        cp b
        jr nz,.l
        ret

choice_out_hook:
        ld hl,ch_anim
        inc (hl)
        ; glide toward the middle of the screen while flying out of it
        ld a,(ch_x)
        ld b,CX
        call ease_to
        ld (ch_x),a
        ld l,a
        ld h,0
        ld (spr_x),hl
        ld a,(ch_y)
        ld b,96
        call ease_to
        ld (ch_y),a
        ld l,a
        ld (spr_y),hl
        ld a,(ch_sel)
        add a,SPR_G_1-1
        ld (spr_id),a
        ld a,(ch_anim)
        ld b,a
        add a,a
        add a,b
        ld b,a
        ld a,66
        sub b
        jr nc,.z
        xor a
.z:     jp draw_sprite_z

; A += (B - A) / 4
ease_to:
        ld c,a
        ld a,b
        sub c
        sra a
        sra a
        add a,c
        ret

;------------------------------------------------------------------------------
; FLY: objects ride a 3D carousel out of the vortex; SPACE seizes the front one
;------------------------------------------------------------------------------
op_fly:
        ld a,(hl)
        inc hl
        ld (fly_n),a
        ld (fly_items),hl
        ld hl,ui_seize
        call print_page
        ld a,0xFF
        ld (fly_front),a
        xor a
        ld (fly_ang),a
        ld (fly_out),a
        ld a,200
        ld (fly_in),a
        ld hl,fly_hook
        ld (frame_hook),hl
.w:     call run_frame
        call fly_label
        ld a,(fly_in)
        or a
        jr nz,.w
        ld a,(keys_new)
        and K_FIRE
        jr z,.w
        ld a,(fly_front)
        ld (fly_sel),a
        ld a,SFX_ZAP
        ld (sfx_req),a
        ld a,1
        ld (fly_out),a
        ld b,30
        call wait_frames
        ld hl,0
        ld (frame_hook),hl
        ld de,0
        ld bc,24*256
        call clear_rect
        ld d,168
        call clear_rows_from
        ; target of selected item: items are 5 bytes [obj][label][target]
        ld a,(fly_sel)
        ld b,a
        add a,a
        add a,a
        add a,b
        ld e,a
        ld d,0
        ld hl,(fly_items)
        add hl,de
        inc hl
        inc hl
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        jp vm_loop

; redraw the label when the front object changes
fly_label:
        ld a,(fly_out)
        or a
        ret nz
        ld a,(fly_cur)
        ld b,a
        ld a,(fly_front)
        cp b
        ret z
        ld a,b
        ld (fly_front),a
        ld d,168
        call clear_rows_from
        ld a,(fly_front)
        ld b,a
        add a,a
        add a,a
        add a,b
        ld e,a
        ld d,0
        ld hl,(fly_items)
        add hl,de
        inc hl
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        jp print_page

fly_hook:
        ld hl,fly_ang
        inc (hl)
        ld a,(fly_out)
        or a
        jr z,.noout
        inc a
        ld (fly_out),a
.noout:
        ld a,(fly_in)
        or a
        jr z,.noin
        sub 8
        jr nc,.in1
        xor a
.in1:   ld (fly_in),a
.noin:  ; compute every item's position
        ld a,(fly_n)
        ld b,a
        ld c,0                  ; item index
        ld ix,fly_state
        ld a,255
        ld (fly_minz),a
.c:     push bc
        ; angle = fly_ang + i*step (step = 256/n)
        ld a,(fly_n)
        cp 3
        ld a,85
        jr z,.st
        ld a,128
.st:    ld d,c
        ld e,a
        mul d,e
        ld a,(fly_ang)
        add a,e
        ld (ix+3),a             ; angle
        ; cos -> depth
        add a,64
        call sin_a
        ld (ix+4),a             ; cos
        ld e,200
        call smul8
        ld b,a
        ld a,102
        sub b
        ld b,a                  ; z
        ld a,(fly_in)
        add a,b
        jr nc,.zi
        ld a,255
.zi:    ld b,a
        ; seize animation
        ld a,(fly_out)
        or a
        jr z,.zs
        ld a,(fly_sel)
        pop de
        push de
        cp e
        jr nz,.back
        ld a,(fly_out)
        add a,a
        add a,a
        add a,a
        ld e,a
        ld a,b
        sub e
        jr nc,.zz
        xor a
        jr .zz
.back:  ld a,(fly_out)
        add a,a
        add a,a
        add a,a
        add a,a
        add a,b
        jr nc,.zz
        ld a,255
.zz:    ld b,a
.zs:    ld a,b
        cp 255
        jr c,.zc
        ld b,254
.zc:    ld (ix+2),b
        ; front-most
        ld a,(fly_minz)
        cp b
        jr c,.nf
        ld a,b
        ld (fly_minz),a
        pop de
        push de
        ld a,e
        ld (fly_cur),a
.nf:    ; x = CX + sin(angle) * 0.7: a wide screen-space ellipse, while the
        ; depth (size + disparity) swings from far behind the screen to
        ; right out in front of it
        ld e,180
        ld a,(ix+3)
        call sin_a
        call smul8
        ld l,a
        rla
        sbc a,a
        ld h,a
        ld de,CX
        add hl,de
        ; while seizing, slide everything toward the centre
        ld a,(fly_out)
        or a
        jr z,.xs
        call fly_pull_x
.xs:    ld (ix+0),l
        ld (ix+1),h
        ; y = CY + 14 + cos*0.19 + bob
        ld a,(ix+4)
        ld e,48
        call smul8
        add a,CY+14
        ld (ix+5),a
        ld a,(fly_ang)
        add a,a
        add a,a
        pop de
        push de
        ld d,e
        ld e,70
        mul d,e
        add a,e
        call sin_a
        sra a
        sra a
        sra a
        add a,(ix+5)
        ld (ix+5),a
        ld de,6
        add ix,de
        pop bc
        inc c
        dec b
        jp nz,.c
        ; draw far to near
        ld a,(fly_n)
        ld (fly_left),a
        ld a,0
        ld (fly_drawn),a
.dl:    ; find farthest undrawn
        ld ix,fly_state
        ld a,(fly_n)
        ld b,a
        ld c,0
        ld d,0                  ; best z+1 (0 = none)
        ld e,0                  ; best index
.fl:    ld a,(fly_drawn)
        push bc
        inc c
        jr .bit
.bl:    rrca
.bit:   dec c
        jr nz,.bl
        pop bc
        bit 0,a
        jr nz,.nx
        ld a,(ix+2)
        inc a
        cp d
        jr c,.nx
        ld d,a
        ld e,c
.nx:    push de
        ld de,6
        add ix,de
        pop de
        inc c
        djnz .fl
        ld a,d
        or a
        ret z
        ; mark drawn
        ld b,e
        inc b
        ld a,1
        jr .mk
.mkl:   add a,a
.mk:    djnz .mkl
        ld hl,fly_drawn
        or (hl)
        ld (hl),a
        ; draw item e
        ld a,e
        ld b,a
        add a,a
        add a,b
        add a,a
        ld c,a
        ld b,0
        ld ix,fly_state
        add ix,bc
        ld a,e
        ld b,a
        add a,a
        add a,a
        add a,b
        ld c,a
        ld b,0
        ld hl,(fly_items)
        add hl,bc
        ld a,(hl)
        ld (spr_id),a
        ld l,(ix+0)
        ld h,(ix+1)
        ld (spr_x),hl
        ld l,(ix+5)
        ld h,0
        ld (spr_y),hl
        ld a,(ix+2)
        call draw_sprite_z
        jr .dl

; HL = x : move toward CX in proportion to fly_out (0..30)
fly_pull_x:
        push hl
        ld de,CX
        or a
        sbc hl,de               ; signed offset (-128..127)
        ld a,l
        ld b,a
        ld a,(fly_out)
        cp 30
        jr c,.o
        ld a,30
.o:     ld c,a
        ld a,30
        sub c
        add a,a
        add a,a
        add a,a                 ; (30-out)*8 = 240 .. 0
        ld e,a
        ld a,b
        call smul8
        ld l,a
        rla
        sbc a,a
        ld h,a
        ld de,CX
        add hl,de
        pop de
        ret

;------------------------------------------------------------------------------
; ENDING: "THE END" swoops out of the vortex
;------------------------------------------------------------------------------
op_ending:
        ld a,(hl)
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (en_line),de
        call mark_found
        ld hl,(en_line)
        call print_page
        call show_found
        ld hl,ui_again
        call print_page
        ld a,SFX_CHIME
        ld (sfx_req),a
        xor a
        ld (en_t),a
        ld (en_exit),a
        ld hl,end_hook
        ld (frame_hook),hl
.w:     call run_frame
        ld a,(en_t)
        cp 60
        jr c,.w
        ld a,(keys_new)
        and K_FIRE
        jr z,.w
        ld a,SFX_WHOOSH
        ld (sfx_req),a
        ld a,1
        ld (en_exit),a
        ld b,26
        call wait_frames
        ld hl,0
        ld (frame_hook),hl
        call clear_everything
        jp vm_restart

end_letters:
        db SPR_G_T,44, SPR_G_H,76, SPR_G_E,108, SPR_G_E,150, SPR_G_N,182, SPR_G_D,214

end_hook:
        ld a,(en_t)
        cp 250
        jr nc,.t
        inc a
        ld (en_t),a
.t:     ld a,(en_exit)
        or a
        jr z,.ne
        inc a
        ld (en_exit),a
.ne:    xor a
        ld (en_i),a
        ld hl,end_letters
.l:     ld a,(hl)
        inc hl
        ld (spr_id),a
        ld a,(hl)
        inc hl
        ld (en_tx),a
        push hl
        ; progress p = t - 6*i
        ld a,(en_i)
        ld b,a
        add a,a
        add a,b
        add a,a
        ld b,a
        ld a,(en_t)
        sub b
        jr c,.skip
        cp 32
        jr c,.p
        ld a,31
.p:     ld (en_p),a
        ; x = CX + (tx-CX)*p/32
        ld a,(en_tx)
        sub CX
        ld b,a
        ld a,(en_p)
        add a,a
        add a,a
        add a,a
        ld e,a
        ld a,b
        call smul8
        ld l,a
        rla
        sbc a,a
        ld h,a
        ld de,CX
        add hl,de
        ld (spr_x),hl
        ; y = CY + (52-CY)*p/32
        ld a,(en_p)
        add a,a
        add a,a
        add a,a
        ld e,a
        ld a,(52-CY)&255
        call smul8
        add a,CY
        ld l,a
        ld h,0
        ld (spr_y),hl
        ; z = 255 - p*6, then bob
        ld a,(en_p)
        ld b,a
        add a,a
        add a,b
        add a,a
        ld b,a
        ld a,255
        sub b
        ld c,a
        ld a,(en_i)
        ld d,a
        ld e,40
        mul d,e
        ld a,(en_t)
        add a,a
        add a,a
        add a,e
        call sin_a
        ld e,60
        call smul8
        add a,c
        ld c,a
        ld a,(en_exit)
        add a,a
        add a,a
        add a,a
        ld b,a
        ld a,c
        sub b
        jr nc,.z
        xor a
.z:     call draw_sprite_z
.skip:  pop hl
        ld a,(en_i)
        inc a
        ld (en_i),a
        cp 6
        jp nz,.l
        ret
