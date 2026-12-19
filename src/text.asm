;==============================================================================
; text: subtitle bars, typewriter, big stereo title text
; Text page: [nlines] { [x][y][visible len] bytes... 0 } * nlines
; Bytes 1..3 inside a line are narrator pauses.
;==============================================================================

; A = char, D = y, E = x : draw into background, then sync both buffers
draw_char:
        push de
        sub 32
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld bc,font
        add hl,bc
        ex de,hl                ; DE = glyph, H = y, L = x
        ld b,8
.row:   push bc
        ld a,h
        rlca
        rlca
        rlca
        and 7
        add a,PG_BG
        nextreg NR_MMU0,a
        push hl
        ld a,h
        and 31
        ld h,a
        ld a,(de)
        inc de
        ld c,a
        ld b,8
.px:    ld a,(text_bg)
        sla c
        jr nc,.bg
        ld a,(text_fg)
.bg:    ld (hl),a
        inc l
        djnz .px
        pop hl
        inc h
        pop bc
        djnz .row
        pop de
        ld bc,0x0808
        jp sync_rect

; D = glyph y, E = x, A = visible length : black bar behind a line
draw_bar:
        ld b,a
        ld a,e
        sub 4
        jr nc,.x
        xor a
.x:     ld e,a
        ld a,b
        add a,a
        add a,a
        add a,a
        add a,8
        ld c,a
        ld a,e
        add a,c
        jr nc,.wok
        ld a,e
        neg
        ld c,a
.wok:   ld a,d
        sub 2
        ld d,a
        ld b,12
        ld a,0xFF
        ld (fr_mask),a
        push de
        push bc
        ld a,(text_bg)
        call fill_bg
        pop bc
        pop de
        jp sync_rect

; HL -> line. Prints instantly. Returns HL after the line.
print_line:
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        inc hl
        push hl
        push de
        call draw_bar
        pop de
        pop hl
.c:     ld a,(hl)
        inc hl
        or a
        ret z
        cp 4
        jr c,.c
        push hl
        push de
        call draw_char
        pop de
        pop hl
        ld a,e
        add a,8
        ld e,a
        jr .c

; HL -> page. Prints all lines instantly. Returns HL after the page.
print_page:
        ld a,(hl)
        inc hl
        or a
        ret z
        ld b,a
.l:     push bc
        call print_line
        pop bc
        djnz .l
        ret

; HL -> page. Typewriter. Returns HL after the page. Sets tw_top.
type_page:
        ld a,(hl)
        inc hl
        ld (tw_n),a
        inc hl
        ld a,(hl)
        dec hl
        sub 4
        ld (tw_top),a
        xor a
        ld (tw_fast),a
.line:  ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld (tw_x),de
        push hl
        call draw_bar
        pop hl
.ch:    ld a,(hl)
        inc hl
        or a
        jr z,.eol
        cp 4
        jr c,.pause
        push hl
        ld de,(tw_x)
        call draw_char
        ld a,(tw_x)
        add a,8
        ld (tw_x),a
        ld a,(tw_fast)
        or a
        jr nz,.nofr
        ld a,(tw_x)
        and 8
        jr z,.noclk
        ld a,SFX_CLICK
        ld (sfx_req),a
.noclk: ld b,2
        call tw_frames
.nofr:  pop hl
        jr .ch
.pause: push hl
        ld b,6
        dec a
        jr z,.pw
        ld b,14
        dec a
        jr z,.pw
        ld b,30
.pw:    ld a,(tw_fast)
        or a
        call z,tw_frames
        pop hl
        jr .ch
.eol:   ld a,(tw_n)
        dec a
        ld (tw_n),a
        jr nz,.line
        ret

; B frames of animation; FIRE switches the typewriter to instant mode
tw_frames:
        push bc
        call run_frame
        pop bc
        ld a,(keys_new)
        and K_FIRE
        jr z,.n
        ld a,1
        ld (tw_fast),a
        ret
.n:     djnz tw_frames
        ret

; wait for FIRE with a bobbing 3D arrow
wait_continue:
        ld hl,arrow_hook
        ld (frame_hook),hl
.l:     call run_frame
        ld a,(keys_new)
        and K_FIRE
        jr z,.l
        ld hl,0
        ld (frame_hook),hl
        ld a,SFX_SELECT
        ld (sfx_req),a
        ret

arrow_hook:
        ld a,SPR_ARROW
        ld (spr_id),a
        ld hl,242
        ld (spr_x),hl
        ld hl,184
        ld (spr_y),hl
        ld a,(frames)
        add a,a
        add a,a
        call sin_a
        sra a
        sra a
        sra a
        add a,62
        jp draw_sprite_z

clear_text:
        ld a,(tw_top)
        ld d,a
        jp clear_rows_from

; HL -> text block (pages until a 0). Types each page, waits, clears.
text_block:
.p:     ld a,(hl)
        or a
        ret z
        call type_page
        push hl
        call wait_continue
        call clear_text
        pop hl
        jr .p

;------------------------------------------------------------------------------
; big stereo text: 2x scale, each eye drawn with its own horizontal offset
;------------------------------------------------------------------------------
; A = char, D = y, E = x (already eye-shifted), C = eye mask. Background only.
big_char_eye:
        push de
        push bc
        sub 32
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld bc,font
        add hl,bc
        pop bc
        ld a,c
        ld (bc_mask),a
        ex de,hl                ; DE = glyph, H = y, L = x
        ld b,8
.row:   push bc
        ld a,(de)
        inc de
        ld (bc_bits),a
        ld c,2                  ; each glyph row -> two pixel rows
.dbl:   push hl
        ld a,h
        rlca
        rlca
        rlca
        and 7
        add a,PG_BG
        nextreg NR_MMU0,a
        ld a,h
        and 31
        ld h,a
        ld a,(bc_bits)
        ld b,8
.px:    rlca
        jr nc,.skip
        push af
        ld a,(bc_mask)
        push bc
        ld c,a
        ld a,0xFF
        xor (hl)
        and c
        xor (hl)
        ld (hl),a
        inc l
        ld a,0xFF
        xor (hl)
        and c
        xor (hl)
        ld (hl),a
        dec l
        pop bc
        pop af
.skip:  inc l
        inc l
        djnz .px
        pop hl
        inc h
        dec c
        jr nz,.dbl
        pop bc
        djnz .row
        pop de
        ret

; HL -> line (big). A = disparity (signed, + = toward viewer).
; Draws bar + both eyes into background (caller syncs).
big_line:
        ld (bl_disp),a
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld (bl_x),de
        ld (bl_ptr),hl
        ; bar: x-8 .. x+16*len+8, y-4 .. y+20
        ld b,a
        ld a,e
        sub 8
        jr nc,.bx
        xor a
.bx:    ld e,a
        ld a,b
        add a,a
        add a,a
        add a,a
        add a,a
        add a,16
        ld c,a
        ld a,e
        add a,c
        jr nc,.bw
        ld a,e
        neg
        ld c,a
.bw:    ld a,d
        sub 4
        ld d,a
        ld b,24
        ld a,0xFF
        ld (fr_mask),a
        ld a,PX_OVL
        call fill_bg
        ; left eye: +disp/2, right eye: -disp/2
        ld a,(bl_disp)
        sra a
        ld c,0xF0
        call .eye
        ld a,(bl_disp)
        sra a
        neg
        ld c,0x0F
.eye:   ld b,a
        ld a,(bl_x)
        add a,b
        ld (bl_cx),a
        ld hl,(bl_ptr)
.ch:    ld a,(hl)
        inc hl
        or a
        ret z
        cp 4
        jr c,.ch
        push hl
        push bc
        ld e,a                  ; char
        ld a,(bl_x+1)
        ld d,a                  ; y
        ld a,(bl_cx)
        ld b,e
        ld e,a                  ; x
        ld a,b                  ; char
        call big_char_eye
        pop bc
        pop hl
        ld a,(bl_cx)
        add a,16
        ld (bl_cx),a
        jr .ch
