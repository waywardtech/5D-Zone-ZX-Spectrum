;==============================================================================
; Layer 2 graphics: buffers, rectangles, dirty lists, stars, stereo sprites
;
; Screen pixel (x,y) of a buffer whose first page is P lives in page
; P + (y >> 5), at offset ((y & 31) << 8) | x.  Destination pages are mapped
; at 0x0000 (MMU0) and source pages at 0x2000 (MMU1).
;==============================================================================

;------------------------------------------------------------------------------
; copy_rect: D=y E=x B=h C=w (0 = 256), pages (cr_src) -> (cr_dst)
;------------------------------------------------------------------------------
copy_rect:
        ld a,b
        or a
        ret z
        ld (cr_h),a
        ld a,d
        ld (cr_y),a
        ld a,e
        ld (cr_x),a
        ld a,c
        ld (cr_w),a
        ld a,0xFF
        ld (cr_lastpg),a
.row:   ld a,(cr_y)
        ld d,a
        rlca
        rlca
        rlca
        and 7
        ld hl,cr_lastpg
        cp (hl)
        jr z,.mapped
        ld (hl),a
        ld c,a
        ld a,(cr_dst)
        add a,c
        nextreg NR_MMU0,a
        ld a,(cr_src)
        add a,c
        nextreg NR_MMU1,a
.mapped:
        ld a,d
        and 31
        ld d,a
        or 0x20
        ld h,a
        ld a,(cr_x)
        ld e,a
        ld l,a
        ld a,(cr_w)
        ld c,a
        ld b,0
        or a
        jr nz,.nz
        inc b
.nz:    ldir
        ld hl,cr_y
        inc (hl)
        ld hl,cr_h
        dec (hl)
        jr nz,.row
        ret

copy_full:
        ld de,0
        ld bc,192*256
        jp copy_rect

;------------------------------------------------------------------------------
; fill_rect: D=y E=x B=h C=w (0=256) A=value, merged with (fr_mask), into (cr_dst)
;------------------------------------------------------------------------------
fill_rect:
        ld (fr_val),a
        ld a,b
        or a
        ret z
        ld (cr_h),a
        ld a,c
        ld (cr_w),a
        ld a,e
        ld (cr_x),a
.row:   ld a,d
        rlca
        rlca
        rlca
        and 7
        ld c,a
        ld a,(cr_dst)
        add a,c
        nextreg NR_MMU0,a
        ld a,d
        and 31
        ld h,a
        ld a,(cr_x)
        ld l,a
        ld a,(cr_w)
        ld b,a
        ld a,(fr_mask)
        ld c,a
        ld a,(fr_val)
        ld e,a
.px:    ld a,e
        xor (hl)
        and c
        xor (hl)
        ld (hl),a
        inc l
        djnz .px
        inc d
        ld hl,cr_h
        dec (hl)
        jr nz,.row
        ret

; fill into the background: D,E,B,C,A as fill_rect, mask in (fr_mask)
fill_bg:
        push af
        ld a,PG_BG
        ld (cr_dst),a
        pop af
        jp fill_rect

;------------------------------------------------------------------------------
; sync_rect: copy background rect to both screen buffers (D,E,B,C kept)
;------------------------------------------------------------------------------
sync_rect:
        push de
        push bc
        ld a,PG_BG
        ld (cr_src),a
        ld a,PG_S0
        ld (cr_dst),a
        call copy_rect
        pop bc
        pop de
        push de
        push bc
        ld a,PG_S1
        ld (cr_dst),a
        call copy_rect
        pop bc
        pop de
        ret

; clear_rect: restore backdrop into background and both buffers
clear_rect:
        push de
        push bc
        ld a,(bd_page)
        ld (cr_src),a
        ld a,PG_BG
        ld (cr_dst),a
        call copy_rect
        pop bc
        pop de
        jp sync_rect

; clear rows D..191 (full width)
clear_rows_from:
        ld a,192
        sub d
        ret z
        ret c
        ld b,a
        ld e,0
        ld c,0
        jp clear_rect

clear_everything:
        ld d,0
        jp clear_rows_from

;------------------------------------------------------------------------------
; A = backdrop index: copy to background and both buffers (call when dark)
;------------------------------------------------------------------------------
load_backdrop_now:
        ld b,a
        add a,a
        add a,b
        add a,a
        add a,PG_BD
        ld (bd_page),a
        ld (cr_src),a
        ld a,PG_BG
        ld (cr_dst),a
        call copy_full
        ld a,PG_BG
        ld (cr_src),a
        ld a,PG_S0
        ld (cr_dst),a
        call copy_full
        ld a,PG_S1
        ld (cr_dst),a
        call copy_full
        xor a
        ld (dirty_cnt0),a
        ld (dirty_cnt1),a
        ret

;------------------------------------------------------------------------------
; double buffering
;------------------------------------------------------------------------------
set_backbuf_vars:
        ld a,(backbuf)
        or a
        jr nz,.one
        ld a,PG_S0
        ld (bufpg),a
        ld hl,dirty_cnt0
        ld (dl_cnt_ptr),hl
        ld hl,dirty_list0
        ld (dl_base),hl
        ret
.one:   ld a,PG_S1
        ld (bufpg),a
        ld hl,dirty_cnt1
        ld (dl_cnt_ptr),hl
        ld hl,dirty_list1
        ld (dl_base),hl
        ret

; D=y E=x B=h C=w : remember a rect drawn into the back buffer
add_dirty:
        push hl
        ld hl,(dl_cnt_ptr)
        ld a,(hl)
        cp MAXDIRTY
        jr nc,.full
        inc (hl)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        push de
        ld de,(dl_base)
        add hl,de
        pop de
        ld (hl),e
        inc hl
        ld (hl),d
        inc hl
        ld (hl),c
        inc hl
        ld (hl),b
.full:  pop hl
        ret

; erase everything drawn into the back buffer last time it was used
frame_begin:
        ld a,PG_BG
        ld (cr_src),a
        ld a,(bufpg)
        ld (cr_dst),a
        ld hl,(dl_cnt_ptr)
        ld a,(hl)
        ld (hl),0
        or a
        ret z
        ld b,a
        ld hl,(dl_base)
.lp:    push bc
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld b,(hl)
        inc hl
        push hl
        call copy_rect
        pop hl
        pop bc
        djnz .lp
        ret

; show the back buffer at the next interrupt, then swap
frame_end:
        ld a,(backbuf)
        or a
        ld a,BANK_S0
        jr z,.b0
        ld a,BANK_S1
.b0:    ld (flip_bank),a
        ld a,1
        ld (flip_req),a
.w:     halt
        ld a,(flip_req)
        or a
        jr nz,.w
        ld a,(backbuf)
        xor 1
        ld (backbuf),a
        jp set_backbuf_vars

; one animation frame: erase, keys, stars, scene hook, flip
run_frame:
        call frame_begin
        call read_keys
        call stars_step
        ld hl,(frame_hook)
        ld a,h
        or l
        call nz,.callhl
        jp frame_end
.callhl:
        jp (hl)

; B = number of frames to run
wait_frames:
        push bc
        call run_frame
        pop bc
        djnz wait_frames
        ret

;------------------------------------------------------------------------------
; stars
;------------------------------------------------------------------------------
stars_init:
        ld ix,star_tab
        ld b,NSTARS
.l:     push bc
        call star_respawn
        call rnd
        ld (ix+2),a
        ld de,3
        add ix,de
        pop bc
        djnz .l
        ret

star_respawn:
        call rnd
        ld (ix+0),a
        call rnd
        ld (ix+1),a
        call rnd
        and 31
        cpl
        ld (ix+2),a
        ret

stars_step:
        ld a,0xFF
        ld (st_lastpg),a
        ld ix,star_tab
        ld b,NSTARS
.l:     push bc
        ld a,(star_speed)
        ld c,a
        ld a,(ix+2)
        sub c
        jr c,.resp
        cp 6
        jr nc,.ok
.resp:  call star_respawn
        ld a,(ix+2)
.ok:    ld (ix+2),a
        call star_draw
        ld de,3
        add ix,de
        pop bc
        djnz .l
        ret

star_draw:
        ld e,a
        ld d,0
        ld hl,persp_tab
        add hl,de
        ld a,(hl)
        ld (st_p),a
        ld hl,dl_tab
        add hl,de
        ld a,(hl)
        ld (st_dl),a
        ld hl,dr_tab
        add hl,de
        ld a,(hl)
        ld (st_dr),a
        ld hl,shade_tab
        add hl,de
        ld a,(hl)
        ld (st_shade),a
        ld a,(st_p)
        ld e,a
        ld a,(ix+1)
        call smul8
        ld l,a
        rla
        sbc a,a
        ld h,a
        ld de,CY
        add hl,de
        ld a,h
        or a
        ret nz
        ld a,l
        cp 192
        ret nc
        ld (st_y),a
        ld a,(st_p)
        ld e,a
        ld a,(ix+0)
        call smul8
        ld l,a
        rla
        sbc a,a
        ld h,a
        ld de,CX
        add hl,de
        ld (st_xc),hl
        ld a,(st_dl)
        ld c,0xF0
        call star_eye
        ld a,(st_dr)
        ld c,0x0F
        ; fall through
star_eye:                       ; A = signed x offset, C = eye mask
        ld e,a
        rla
        sbc a,a
        ld d,a
        ld hl,(st_xc)
        add hl,de
        ld a,h
        or a
        ret nz
        ld e,l
        ld a,(st_y)
        ld d,a
        rlca
        rlca
        rlca
        and 7
        ld b,a
        ld a,(st_lastpg)
        cp b
        jr z,.m
        ld a,b
        ld (st_lastpg),a
        ld a,(bufpg)
        add a,b
        nextreg NR_MMU0,a
        ld a,PG_BG
        add a,b
        nextreg NR_MMU1,a
.m:     ld a,d
        and 31
        or 0x20
        ld h,a
        ld l,e
        ld a,(hl)               ; background pixel
        res 5,h
        and c
        ld b,a
        ld a,0xCC
        and c
        cp b
        ret c                   ; overlay or fixed shade: keep clear
        ret z
        ld a,(st_shade)
        xor (hl)
        and c
        xor (hl)
        ld (hl),a
        ld bc,0x0101
        jp add_dirty

;------------------------------------------------------------------------------
; stereo sprites
;   draw_sprite_z: spr_id, spr_x, spr_y set; A = depth z (0 near .. 255 far)
;   draw_sprite:   spr_id, spr_size, spr_x, spr_y, spr_dl, spr_dr set
;------------------------------------------------------------------------------
draw_sprite_z:
        ld e,a
        ld d,0
        ld hl,size_tab
        add hl,de
        ld a,(hl)
        ld (spr_size),a
        ld hl,dl_tab
        add hl,de
        ld a,(hl)
        ld (spr_dl),a
        ld hl,dr_tab
        add hl,de
        ld a,(hl)
        ld (spr_dr),a
draw_sprite:
        ld a,(spr_static)       ; static sprites go into the background
        or a
        ld a,(bufpg)
        jr z,.bp
        ld a,PG_BG
.bp:    ld (sp_base),a
        ld a,(spr_id)
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,(spr_size)
        ld e,a
        ld d,0
        add hl,de
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        ld de,sprtab
        add hl,de
        ld a,(hl)
        ld (sp_page),a
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld (sp_data),de
        ld a,(hl)
        ld (sp_w),a
        inc hl
        ld a,(hl)
        ld (sp_h),a
        ld a,(spr_tl)           ; top-left mode: no centring
        or a
        jr z,.centre
        ld hl,(spr_y)
        ld (sp_y0),hl
        ld hl,(spr_x)
        ld (sp_xb),hl
        jr .eyes
.centre:
        ld hl,(spr_y)
        ld a,(sp_h)
        srl a
        ld e,a
        ld d,0
        or a
        sbc hl,de
        ld (sp_y0),hl
        ld hl,(spr_x)
        ld a,(sp_w)
        srl a
        ld e,a
        ld d,0
        or a
        sbc hl,de
        ld (sp_xb),hl
.eyes:  ld a,(spr_dl)
        call .eye_x
        ld a,0xF0
        ld (sp_mask),a
        call draw_sprite_eye
        ld a,(spr_dr)
        call .eye_x
        ld a,0x0F
        ld (sp_mask),a
        jp draw_sprite_eye
.eye_x: ld e,a
        rla
        sbc a,a
        ld d,a
        ld hl,(sp_xb)
        add hl,de
        ld (sp_x0),hl
        ret

draw_sprite_eye:
        ; ---- horizontal visibility / clipping
        ld hl,(sp_x0)
        ld a,h
        or a
        jr z,.xpos
        bit 7,a
        ret z                   ; x0 >= 256
        ld a,(sp_w)
        ld e,a
        ld d,0
        add hl,de               ; x0 + w
        bit 7,h
        ret nz
        ld a,h
        or l
        ret z                   ; entirely left of screen
        ld a,l
        ld (sp_cw),a            ; visible width
        xor a
        ld (sp_cx),a
        ld a,1
        ld (sp_clip),a
        jr .ychk
.xpos:  ld a,l
        ld (sp_cx),a
        ld a,(sp_w)
        add a,l
        jr nc,.fits
        jr z,.fits
        ld a,l
        neg
        ld (sp_cw),a            ; 256 - x0
        ld a,1
        ld (sp_clip),a
        jr .ychk
.fits:  ld a,(sp_w)
        ld (sp_cw),a
        xor a
        ld (sp_clip),a
        ; ---- vertical visibility
.ychk:  ld hl,(sp_y0)
        ld a,h
        or a
        jr z,.ypos
        bit 7,a
        ret z                   ; y0 >= 256
        ld a,(sp_h)
        ld e,a
        ld d,0
        add hl,de
        bit 7,h
        ret nz
        ld a,h
        or l
        ret z
        ld a,l                  ; visible rows from top
        ld (sp_ch),a
        xor a
        ld (sp_cy),a
        jr .dirty
.ypos:  ld a,l
        cp 192
        ret nc
        ld (sp_cy),a
        ld a,(sp_h)
        add a,l
        cp 193
        jr c,.yfit
        ld a,192
        sub l
        ld (sp_ch),a
        jr .dirty
.yfit:  ld a,(sp_h)
        ld (sp_ch),a
.dirty: ld a,(spr_static)
        or a
        jr nz,.nodirty
        ld a,(sp_cy)
        ld d,a
        ld a,(sp_cx)
        ld e,a
        ld a,(sp_ch)
        ld b,a
        ld a,(sp_cw)
        ld c,a
        call add_dirty
.nodirty:
        ; ---- draw rows
        ld a,(sp_page)
        nextreg NR_MMU1,a
        ld de,(sp_data)
        ld hl,(sp_y0)
        ld (sp_cury),hl
        ld a,(sp_h)
        ld (sp_rows),a
        ld a,0xFF
        ld (sp_lastpg),a
.row:   ld hl,(sp_cury)
        ld a,h
        or a
        jr nz,.skiprow
        ld a,l
        cp 192
        jr nc,.skiprow
        rlca
        rlca
        rlca
        and 7
        ld b,a
        ld a,(sp_lastpg)
        cp b
        jr z,.m
        ld a,b
        ld (sp_lastpg),a
        ld a,(sp_base)
        add a,b
        nextreg NR_MMU0,a
.m:     ld a,l
        and 31
        ld h,a
        ld a,(sp_mask)
        ld c,a
        ld a,(sp_clip)
        or a
        jr nz,.slow
        ld a,(sp_x0)
        ld l,a
.span:  ld a,(de)
        inc de
        cp 0xFF
        jr z,.rowdone
        add a,l
        ld l,a
        ld a,(de)
        inc de
        ld b,a
.px:    ld a,(de)
        xor (hl)
        and c
        xor (hl)
        ld (hl),a
        inc de
        inc l
        djnz .px
        jr .span
.slow:  ld ix,(sp_x0)
.sspan: ld a,(de)
        inc de
        cp 0xFF
        jr z,.rowdone
        push de
        ld e,a
        ld d,0
        add ix,de
        pop de
        ld a,(de)
        inc de
        ld b,a
.spx:   ld a,ixh
        or a
        jr nz,.sskip
        ld a,ixl
        ld l,a
        ld a,(de)
        xor (hl)
        and c
        xor (hl)
        ld (hl),a
.sskip: inc de
        inc ix
        djnz .spx
        jr .sspan
.skiprow:
        ld a,(de)
        inc de
        cp 0xFF
        jr z,.rowdone
        ld a,(de)
        inc de
        add a,e
        ld e,a
        adc a,d
        sub e
        ld d,a
        jr .skiprow
.rowdone:
        ld hl,(sp_cury)
        inc hl
        ld (sp_cury),hl
        ld hl,sp_rows
        dec (hl)
        jp nz,.row
        ret
