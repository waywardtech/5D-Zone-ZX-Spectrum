;==============================================================================
; variables (all in RAM at the end of the code)
;==============================================================================
frames:         dw 0
seed:           dw 0x1F3D
flip_req:       db 0
flip_bank:      db 0
backbuf:        db 0
bufpg:          db PG_S1
bd_page:        db PG_BD
dl_cnt_ptr:     dw dirty_cnt1
dl_base:        dw dirty_list1
frame_hook:     dw 0

; palette animation
pal_phase:      dw 0
pal_speed:      dw 48
pal_bright:     db 0
pal_target:     db 7
pal_flash:      db 0
lev_rh:         ds 16
lev_ch:         ds 16
lev_cb:         ds 16

; sound
sfx_req:        db 0
sfx2_req:       db 0
sfx3_req:       db 0
ay_mixer:       db 0
ay_noise:       db 0
chan_state:     ds CH_SIZE*NCHAN

; keys
keys_now:       db 0
keys_new:       db 0
flat_mode:      db 0            ; 1 = 2D, no glasses
flat_held:      db 0            ; G was down last frame

; rect helpers
cr_src:         db 0
cr_dst:         db 0
cr_x:           db 0
cr_y:           db 0
cr_w:           db 0
cr_h:           db 0
cr_lastpg:      db 0
fr_mask:        db 0xFF
fr_val:         db 0

; stars
star_speed:     db 3
st_lastpg:      db 0
st_p:           db 0
st_dl:          db 0
st_dr:          db 0
st_shade:       db 0
st_y:           db 0
st_xc:          dw 0
star_tab:       ds NSTARS*3

; sprites
spr_id:         db 0
spr_size:       db 0
spr_x:          dw 0
spr_y:          dw 0
spr_dl:         db 0
spr_dr:         db 0
spr_tl:         db 0
spr_static:     db 0
sp_base:        db 0
sp_page:        db 0
sp_data:        dw 0
sp_w:           db 0
sp_h:           db 0
sp_xb:          dw 0
sp_x0:          dw 0
sp_y0:          dw 0
sp_mask:        db 0
sp_clip:        db 0
sp_cx:          db 0
sp_cy:          db 0
sp_cw:          db 0
sp_ch:          db 0
sp_cury:        dw 0
sp_rows:        db 0
sp_lastpg:      db 0

; teletype
text_fg:        db PX_WHITE
text_bg:        db PX_OVL
tw_fast:        db 0
tw_x:           db 0
tw_c:           db 0
tb_ptr:         dw 0
tb_keep:        db 0
tt_count:       db 0
tt_top:         db 192
tt_rtop:        db 0
tt_left:        db 0
tt_new:         dw 0
tt_lines:       ds TT_MAX*2

; title text
tx_size:        db 0
tx_disp:        db 0
tx_static:      db 0
tx_xoff:        db 0
tx_y:           db 0
tx_n:           db 0
tx_ptr:         dw 0
tx_w:           db 0
tx_x0:          db 0
tx_pen:         db 0
found_buf:      ds 40

; crawl
CW_MAXL         equ 64
cw_n:           db 0
cw_ptrs:        ds CW_MAXL*2
cw_end:         dw 0
cw_scroll:      ds 3
cw_last:        db 0
cw_u:           dw 0
cw_i:           db 0
cw_ul:          db 0
cw_lastpg1:     db 0
cw_len:         db 0
cw_txt:         dw 0
cw_sz:          db 0
cw_y:           db 0
cw_dl:          db 0
cw_dr:          db 0
cw_advb:        dw 0
cw_dirb:        dw 0
cw_w:           db 0
cw_pen:         db 0
cw_c:           db 0
cw_ry:          db 0
cw_rows:        db 0
cw_band:        db 0

; story
vars:           ds 8
found_bits:     dw 0
found_count:    db 0
bd_next:        db 0
bd_savet:       db 0

; scenes
ti_t:           db 0
ti_in:          db 0
ti_exit:        db 0
ti_i:           db 0
tc_hold:        db 0
tc_page:        dw 0
tc_d:           db 0
tc_sp:          dw 0
ch_n:           db 0
ch_opts:        dw 0
ch_sel:         db 0
ch_anim:        db 0
ch_x:           db 0
ch_y:           db 0
ch_i:           db 0
ch_dx:          ds 3
ch_dy:          ds 3
fly_n:          db 0
fly_items:      dw 0
fly_front:      db 0
fly_cur:        db 0
fly_ang:        db 0
fly_in:         db 0
fly_out:        db 0
fly_sel:        db 0
fly_minz:       db 0
fly_left:       db 0
fly_drawn:      db 0
fly_state:      ds 6*3          ; x(2) z angle cos y
en_line:        dw 0
en_t:           db 0
en_exit:        db 0
en_i:           db 0
en_tx:          db 0
en_p:           db 0

; key game
kg_targets:     dw 0
kg_hx:          db 0
kg_hy:          db 0
kg_kx:          db 0
kg_ky:          db 0
kg_kz:          db 0
kg_hot:         db 0
kg_caught:      db 0
kg_a1:          dw 0
kg_a2:          dw 0
kg_a3:          dw 0
kg_sptr:        dw 0
kg_secs:        db 0
kg_next:        dw 0
kg_outcome:     db 0
kg_ins:         db 0
kg_turn:        db 0
kg_t:           db 0
kg_ss:          db 0
kg_ps:          dw 0
kg_pt:          db 0
kg_strip:       db 0
dd_off:         db 0

dirty_cnt0:     db 0
dirty_cnt1:     db 0
dirty_list0:    ds MAXDIRTY*4
dirty_list1:    ds MAXDIRTY*4
