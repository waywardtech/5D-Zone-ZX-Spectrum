;==============================================================================
; text: the teletype, comic-caption title text, and the perspective crawl
;
; Teletype block (long copy):  { para }* 0
;   para = [nlines] { [x][vislen] bytes... 0 } * nlines
;   Bytes 1..3 inside a line are narrator pauses.  Lines are centred by the
;   story compiler; the newest line is typed at the bottom of the screen and
;   older lines feed upwards, like paper out of a teleprinter.
;
; Title string: [n] glyph ids...  (comic font sprites, centred at run time)
; Title record: [y][size][disparity] + title string
; Crawl:        [nlines] { [n] ascii... }
;==============================================================================
TT_BOTTOM       equ 180         ; y of the line being typed
TT_PITCH        equ 12
TT_MAX          equ 8           ; lines kept on screen

; A = char, D = y, E = x : draw into background, then sync both buffers
draw_char:
        push de
        call draw_char_ns
        pop de
        ld bc,0x0808
        jp sync_rect

; A = char, D = y, E = x : draw into the background only
draw_char_ns:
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
        ret

; D = glyph y, E = x, A = visible length : black bar behind a line (background)
draw_bar_ns:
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
        ld b,TT_PITCH
        ld a,0xFF
        ld (fr_mask),a
        ld a,(text_bg)
        jp fill_bg

; HL -> line, D = y : bar and every character into the background.
draw_line_ns:
        ld e,(hl)
        inc hl
        ld a,(hl)
        inc hl
        push hl
        push de
        call draw_bar_ns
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
        call draw_char_ns
        pop de
        pop hl
        ld a,e
        add a,8
        ld e,a
        jr .c

;------------------------------------------------------------------------------
; teletype
;------------------------------------------------------------------------------
tt_reset:
        xor a
        ld (tt_count),a
        ld a,192
        ld (tt_top),a
        ret

; HL = new line (0 = blank): feed the paper up one line.  Older lines are
; redrawn one line higher; the new line gets its bar, ready to be typed.
tt_feed:
        ld (tt_new),hl
        ld a,(tt_count)
        cp TT_MAX
        jr c,.room
        ld hl,tt_lines+2        ; drop the oldest line
        ld de,tt_lines
        ld bc,(TT_MAX-1)*2
        ldir
        ld a,TT_MAX-1
.room:  ld l,a
        inc a
        ld (tt_count),a
        ld h,0
        add hl,hl
        ld de,tt_lines
        add hl,de
        ld de,(tt_new)
        ld (hl),e
        inc hl
        ld (hl),d
        ; region top = TT_BOTTOM - (count-1)*TT_PITCH - 2
        ld a,(tt_count)
        dec a
        ld e,a
        ld d,TT_PITCH
        mul d,e
        ld a,TT_BOTTOM-2
        sub e
        ld (tt_rtop),a
        ld b,a
        ld a,(tt_top)
        cp b
        jr c,.keep
        ld a,b
        ld (tt_top),a
.keep:  ; restore the backdrop under the whole region (background only)
        ld a,(bd_page)
        ld (cr_src),a
        ld a,PG_BG
        ld (cr_dst),a
        ld a,(tt_rtop)
        ld d,a
        ld a,192
        sub d
        ld b,a
        ld e,0
        ld c,0
        call copy_rect
        ; redraw the lines, oldest at the top
        ld a,(tt_count)
        ld b,a
        ld hl,tt_lines
        ld a,(tt_rtop)
        add a,2
        ld d,a                  ; glyph y of the oldest line
.l:     push bc
        push de
        ld e,(hl)
        inc hl
        ld a,(hl)
        inc hl
        push hl
        ld h,a
        ld l,e
        or l
        jr z,.blank
        ld a,b
        dec a
        jr z,.newest
        call draw_line_ns
        jr .blank
.newest:
        ld e,(hl)               ; bar only: the line is about to be typed
        inc hl
        ld a,(hl)
        call draw_bar_ns
.blank: pop hl
        pop de
        ld a,d
        add a,TT_PITCH
        ld d,a
        pop bc
        djnz .l
        ; show it
        ld a,(tt_rtop)
        ld d,a
        ld a,192
        sub d
        ld b,a
        ld e,0
        ld c,0
        call sync_rect
        ld a,SFX_FEED
        ld (sfx3_req),a
        ret

; HL -> line: type it at the bottom.  Returns HL after the line.
tt_type:
        ld a,(hl)
        inc hl
        inc hl
        ld (tw_x),a
.ch:    ld a,(hl)
        inc hl
        or a
        ret z
        cp 4
        jr c,.pause
        push hl
        ld (tw_c),a
        ld e,a
        ld a,(tw_x)
        ld d,TT_BOTTOM
        ld b,e
        ld e,a
        ld a,b
        call draw_char
        ld a,(tw_x)
        add a,8
        ld (tw_x),a
        ld a,(tw_fast)
        or a
        jr nz,.nofr
        ld a,(tw_c)
        cp ' '
        jr z,.quiet
        and 7                   ; each letter strikes its own petal
        add a,SFX_STRIKE0
        ld (sfx2_req),a
.quiet: ld b,2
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

; HL -> teletype block.  Types every paragraph, waiting for SPACE after each.
; With (tb_keep) set, the last paragraph stays on screen with no wait.
text_block:
        call tt_reset
        ld (tb_ptr),hl
.para:  ld hl,(tb_ptr)
        ld a,(hl)
        or a
        jr z,.done
        inc hl
        ld (tt_left),a
        ld a,(tt_count)
        or a
        jr z,.first
        push hl
        ld hl,0                 ; a blank line between paragraphs
        call tt_feed
        pop hl
.first: xor a
        ld (tw_fast),a
.line:  push hl
        call tt_feed
        pop hl
        call tt_type
        ld a,(tt_left)
        dec a
        ld (tt_left),a
        jr nz,.line
        ld (tb_ptr),hl
        ld a,SFX_TTBELL
        ld (sfx2_req),a
        ld a,(tb_keep)
        or a
        jr z,.wait
        ld a,(hl)
        or a
        jr z,.done              ; last paragraph of a choice: keep it up
.wait:  call wait_continue
        jr .para
.done:  ld a,(tb_keep)
        or a
        call z,clear_text
        xor a
        ld (tb_keep),a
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
        ld hl,246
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

; remove the teletype paper
clear_text:
        ld a,(tt_top)
        ld d,a
        call clear_rows_from
        jp tt_reset

;------------------------------------------------------------------------------
; title text: comic-caption glyph sprites, centred, at a chosen depth
;------------------------------------------------------------------------------
; HL -> title record [y][size][disparity][n] glyphs: draw it into the background
tx_rec:
        ld d,(hl)
        inc hl
        ld a,(hl)
        inc hl
        ld (tx_size),a
        ld a,(hl)
        inc hl
        ld (tx_disp),a
        ld a,1
        ld (tx_static),a
        ; fall through
; HL -> title string, D = top y; tx_size, tx_disp, tx_static set.
; Sets tx_x0 (left edge) and tx_w (width).  Returns HL after the string.
tx_draw:
        ld a,d
        ld (tx_y),a
        ld a,(hl)
        inc hl
        ld (tx_n),a
        ld (tx_ptr),hl
        ; width = sum of advances at this size
        ld b,a
        ld c,0
        or a
        jr z,.wd
.w:     ld a,(hl)
        inc hl
        push hl
        call tx_adv
        add a,c
        jr nc,.wok
        ld a,255
.wok:   ld c,a
        pop hl
        djnz .w
.wd:    ld a,c
        ld (tx_w),a
        srl a
        ld b,a
        ld a,(tx_xoff)
        add a,128
        sub b
        ld (tx_x0),a
        ld (tx_pen),a
        ; eye offsets: left = (d+1)>>1, right = left - d
        ld a,(tx_disp)
        ld b,a
        inc a
        sra a
        ld (spr_dl),a
        sub b
        ld (spr_dr),a
        ld a,1
        ld (spr_tl),a
        ld a,(tx_static)
        ld (spr_static),a
        ld a,(tx_size)
        ld (spr_size),a
        ld hl,(tx_ptr)
        ld a,(tx_n)
        or a
        jr z,.done
        ld b,a
.g:     push bc
        ld a,(hl)
        inc hl
        push hl
        ld c,a
        or a
        jr z,.space
        add a,SPR_T0
        ld (spr_id),a
        ld a,(tx_pen)
        ld l,a
        ld h,0
        dec hl                  ; glyph column 0 is one pixel left of the pen
        ld (spr_x),hl
        ld a,(tx_y)
        ld l,a
        ld h,0
        ld (spr_y),hl
        push bc
        call draw_sprite
        pop bc
.space: ld a,c
        call tx_adv
        ld b,a
        ld a,(tx_pen)
        add a,b
        jr nc,.pok
        ld a,255
.pok:   ld (tx_pen),a
        pop hl
        pop bc
        djnz .g
.done:  xor a
        ld (spr_tl),a
        ld (spr_static),a
        ld a,(tx_static)
        or a
        ret z
        ; static: show the rows it covers
        push hl
        ld a,(tx_size)
        ld e,a
        ld d,0
        ld hl,t_hgt
        add hl,de
        ld b,(hl)
        inc b
        inc b
        ld a,(tx_y)
        ld d,a
        add a,b
        cp 193
        jr c,.hok
        ld a,192
        sub d
        ld b,a
.hok:   ld e,0
        ld c,0
        call sync_rect
        pop hl
        ret

; HL -> [n] title records: draw them all into the background
tx_block:
        ld a,(hl)
        inc hl
        or a
        ret z
        ld b,a
.l:     push bc
        call tx_rec
        pop bc
        djnz .l
        ret

; A = glyph -> A = advance at tx_size (keeps BC)
tx_adv: ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,(tx_size)
        ld e,a
        ld d,0
        add hl,de
        ld de,tadv
        add hl,de
        ld a,(hl)
        ret

; "STORIES FOUND: n OF 13" at y = D (static)
show_found:
        push de
        ld de,found_buf+1
        ld hl,ui_found_pre
        call tx_cat
        ld a,(found_count)
        ld c,TG_0-1
.t:     inc c
        sub 10
        jr nc,.t
        add a,10+TG_0
        ld b,a
        ld a,c
        cp TG_0
        jr z,.one
        ld (de),a
        inc de
.one:   ld a,b
        ld (de),a
        inc de
        ld hl,ui_found_post
        call tx_cat
        ex de,hl
        ld de,found_buf+1
        or a
        sbc hl,de
        ld a,l
        ld (found_buf),a
        pop de
        ld a,UI_FOUND_SIZE
        ld (tx_size),a
        ld a,UI_FOUND_DISP
        ld (tx_disp),a
        ld a,1
        ld (tx_static),a
        ld hl,found_buf
        jp tx_draw

; HL -> title string: append its glyphs at DE
tx_cat: ld a,(hl)
        inc hl
        or a
        ret z
        ld c,a
        ld b,0
        ldir
        ret

;------------------------------------------------------------------------------
; the crawl: lines of text slide up a plane that tilts away into the spiral
;------------------------------------------------------------------------------
CW_SLOW         equ 0x001D      ; u per frame (8.8): one line every ~1.7 s
CW_FAST         equ 0x00A0      ; holding SPACE
CW_DONE         equ 70          ; last line this far away: speed it home

op_crawl:
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ex de,hl
        ; index the lines
        ld a,(hl)
        inc hl
        ld (cw_n),a
        ld b,a
        ld de,cw_ptrs
.ix:    ld a,l
        ld (de),a
        inc de
        ld a,h
        ld (de),a
        inc de
        ld a,(hl)
        inc a
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        djnz .ix
        ; finished when the last line is CR_UMAX away: ((n-1)*PITCH + UMAX)
        ld a,(cw_n)
        dec a
        ld e,a
        ld d,CR_PITCH
        mul d,e
        ld hl,CR_UMAX
        add hl,de
        ld (cw_end),hl
        ld hl,0
        ld (cw_scroll),hl
        ld a,(frames)
        ld (cw_last),a
        ld hl,ui_hurry
        call tx_rec
        ld hl,cw_hook
        ld (frame_hook),hl
.run:   call run_frame
        ld hl,(cw_scroll+1)     ; whole u (16-bit, high byte of 8.8 + extra)
        ld a,(cw_scroll+2)
        ld h,a
        ld de,(cw_end)
        or a
        sbc hl,de
        jr c,.run
        ld hl,0
        ld (frame_hook),hl
        ld de,0
        ld bc,24*256
        call clear_rect
        ld b,2
        call wait_frames
        pop hl
        jp vm_loop

cw_hook:
        ; time based: advance by elapsed frames x speed
        ld a,(frames)
        ld b,a
        ld a,(cw_last)
        ld c,a
        ld a,b
        ld (cw_last),a
        sub c
        ld b,a                  ; frames elapsed (1..3)
        ld de,CW_SLOW
        ld a,(keys_now)
        and K_FIRE
        jr z,.slow
        ld de,CW_FAST
.slow:  ; past the readable part? hurry the last lines home
        ld hl,(cw_end)
        push de
        ld de,CR_UMAX-CW_DONE
        or a
        sbc hl,de
        ex de,hl
        ld hl,(cw_scroll+1)
        ld a,(cw_scroll+2)
        ld h,a
        or a
        sbc hl,de
        pop de
        jr c,.adv
        ld de,CW_FAST*2
.adv:   ld a,b
        or a
        jr z,.draw
.add:   ld hl,(cw_scroll)
        add hl,de
        ld (cw_scroll),hl
        jr nc,.nc
        ld hl,cw_scroll+2
        inc (hl)
.nc:    djnz .add
.draw:  ; u of line 0 = whole part of the scroll
        ld hl,(cw_scroll+1)
        ld a,(cw_scroll+2)
        ld h,a
        ld (cw_u),hl
        xor a
        ld (cw_i),a
        ld a,0xFF
        ld (cw_lastpg1),a
.ln:    ld hl,(cw_u)
        bit 7,h
        ret nz                  ; this line and the rest have not arrived yet
        ld a,h
        or a
        jr nz,.next             ; gone over the horizon
        ld a,l
        cp CR_UMAX
        jr nc,.next
        ld (cw_ul),a
        ld a,(cw_i)
        add a,a
        ld e,a
        ld d,0
        ld hl,cw_ptrs
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a
        ld a,(cw_ul)
        call cw_line
.next:  ld hl,(cw_u)
        ld de,-CR_PITCH
        add hl,de
        ld (cw_u),hl
        ld a,(cw_i)
        inc a
        ld (cw_i),a
        ld b,a
        ld a,(cw_n)
        cp b
        jr nz,.ln
        ret

; HL -> crawl line, A = u (distance along the plane)
cw_line:
        ld e,a
        ld d,0
        ld a,(hl)               ; character count
        or a
        ret z                   ; paragraph gap
        ld (cw_len),a
        inc hl
        ld (cw_txt),hl
        ld hl,crawl_tab+256
        add hl,de
        ld a,(hl)
        cp 0xFF
        ret z                   ; too far away to see
        ld (cw_sz),a
        ld hl,crawl_tab
        add hl,de
        ld a,(hl)
        cp 192
        ret nc                  ; still below the screen
        ld (cw_y),a
        ld hl,crawl_tab+512
        add hl,de
        ld a,(hl)
        ld (cw_dl),a
        ld hl,crawl_tab+768
        add hl,de
        ld a,(hl)
        ld (cw_dr),a
        ld hl,crawl_tab+1024
        add hl,de
        ld a,(hl)
        and 0xF0
        ld (cw_lp.vl+1),a
        ld a,(hl)
        and 0x0F
        ld (cw_lp.vr+1),a
        ; tables for this size: adv = crawl_adv + sz*95, dir = crawl_dir + sz*285
        ld a,(cw_sz)
        ld e,a
        ld d,95
        mul d,e
        ld hl,crawl_adv
        add hl,de
        ld (cw_advb),hl
        ld h,d
        ld l,e
        add hl,hl
        add hl,de
        ld de,crawl_dir
        add hl,de
        ld (cw_dirb),hl
        ; width
        ld hl,(cw_txt)
        ld a,(cw_len)
        ld b,a
        ld c,0
.w:     ld a,(hl)
        inc hl
        push hl
        call cw_adv
        add a,c
        ld c,a
        pop hl
        djnz .w
        ld a,c
        ld (cw_w),a
        srl a
        ld b,a
        ld a,128
        sub b
        ld (cw_pen),a
        ; dirty rect: x = pen-1+min(dl,dr), w = width+3+|dl-dr|, clipped
        ld a,(cw_dl)
        ld b,a
        ld a,(cw_dr)
        ld c,a
        sub b                   ; dr - dl
        jp p,.dpos
        neg
        ld b,c                  ; min = dr
.dpos:  ld e,a
        ld a,(cw_w)
        add a,e
        add a,3
        ld c,a
        ld a,(cw_pen)
        dec a
        add a,b
        ld e,a
        add a,c
        jr nc,.wclip
        jr z,.wclip
        ld a,e
        neg
        ld c,a
.wclip: ld a,(cw_sz)
        ld l,a
        ld h,0
        push de
        ld de,cr_lh
        add hl,de
        pop de
        ld b,(hl)
        ld a,(cw_y)
        ld d,a
        add a,b
        cp 193
        jr c,.hk
        ld a,192
        sub d
        ld b,a
.hk:
        call add_dirty
        ; draw every glyph
        ld hl,(cw_txt)
        ld a,(cw_len)
        ld b,a
.g:     push bc
        ld a,(hl)
        inc hl
        push hl
        ld (cw_c),a
        cp ' '
        jr z,.adv
        sub 32
        ld e,a
        ld d,0
        ld hl,(cw_dirb)
        add hl,de
        add hl,de
        add hl,de
        ld a,(hl)               ; page
        inc hl
        ld e,(hl)
        inc hl
        ld d,(hl)               ; DE -> glyph record
        ld hl,cw_lastpg1
        cp (hl)
        jr z,.pg
        ld (hl),a
        nextreg NR_MMU1,a
.pg:    ld a,(cw_pen)
        dec a
        ld c,a
        ld a,(cw_dl)
        add a,c
        ld (cw_lp.pl+1),a
        ld a,(cw_dr)
        add a,c
        ld (cw_lp.pr+1),a
        call cw_glyph
.adv:   ld a,(cw_c)
        call cw_adv
        ld b,a
        ld a,(cw_pen)
        add a,b
        ld (cw_pen),a
        pop hl
        pop bc
        djnz .g
        ret

; A = char -> A = advance at this size (keeps BC)
cw_adv: sub 32
        ld hl,(cw_advb)
        add a,l
        ld l,a
        adc a,h
        sub l
        ld h,a
        ld a,(hl)
        ret

; DE -> glyph record [yoff][nrows] rows...; draws both eyes into the back buffer
cw_glyph:
        ld a,(de)
        inc de
        ld b,a
        ld a,(cw_y)
        add a,b
        ld (cw_ry),a
        ld a,(de)
        inc de
        or a
        ret z
        ld (cw_rows),a
        ld a,0xFF
        ld (cw_band),a
.row:   ld a,(cw_ry)
        cp 192
        jr nc,.skip
        ld b,a
        rlca
        rlca
        rlca
        and 7
        ld c,a
        ld a,(cw_band)
        cp c
        jr z,.mapped
        ld a,c
        ld (cw_band),a
        ld a,(bufpg)
        add a,c
        nextreg NR_MMU0,a
.mapped:
        ld a,b
        and 31
        ld h,a
        call cw_lp
        jr .nextrow
.skip:  ld a,(de)
        inc de
        cp 0xFF
        jr z,.nextrow
        inc de
        jr .skip
.nextrow:
        ld hl,cw_ry
        inc (hl)
        ld hl,cw_rows
        dec (hl)
        jr nz,.row
        ret

; one row of runs at H: (x, len) pairs until 0xFF.  Immediates are patched.
cw_lp:
.run:   ld a,(de)
        inc de
        cp 0xFF
        ret z
        ld c,a
        ld a,(de)
        ld b,a
        ld a,c
.pl:    add a,0                 ; left pen
        ld l,a
.lp:    ld a,(hl)
        and 0x0F
.vl:    or 0                    ; left shade
        ld (hl),a
        inc l
        djnz .lp
        ld a,(de)
        inc de
        ld b,a
        ld a,c
.pr:    add a,0                 ; right pen
        ld l,a
.rp:    ld a,(hl)
        and 0xF0
.vr:    or 0                    ; right shade
        ld (hl),a
        inc l
        djnz .rp
        jr .run
