"""The patch.py checks the M1 Plus fails until the iPod UI item that ports them lands (gaprun.py).

Each is a top-level statement of patch.py, keyed by a hash of its source and its number among identical ones, and
listed under the docs/m1plus-ipod-ui.md item that makes it pass; that item's commit drops its entries (a listed
check that passes fails the run). After an edit to patch.py, GAPS_DUMP=gaps.json python3 test/m1plus/patch.py BUILD
writes every failing check, to rekey the list."""
GAPS = {
    # Classic (1.6.7): its own geometry set boots V1.32 immediates (theme_boot), and its bar, rows, fonts, pane and
    # Library on Home with it; the M1 builds Minimal and Modern only (tools/m1plus.py m1_themes)
    'cc7d75a39e': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14202 for config,preset in (({},0),({**C,K:'1'},1),({**C,K:'2'},2),({**C,K:'3','HOME':'1'},3),({
    'a361fff5ed': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14223 for preset in range(4):
    'de54ed5ea1': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14291 assert m.config_reads==[('/mnt/data/config.ini','IPOD',key,'0') for key in ('ACCENT','HOME
    '162a1d4cea': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14310 assert gradient({'CLASSIC_LIGHT_ACCENT':'1','THEME':'1'},[red,grey])[1]==[red,grey]; passe
    'ddf72f93ef': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14390 for config,name,fmt in (({'CLASSIC_LIGHT_ACCENT':'1','THEME':'1'},'switch_on',3),({},'file
    'f3f429792c': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14397 for t in ('1','2'):
    '4544463931': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14407 for config,name,square in (({'THEME':'1'},'play_defaultcover',1),({'THEME':'2'},'default_a
    '911eb3e3c1': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14476 for preset,config in [(p,c) for p in CLASSIC for c in ({'CLASSIC_LIGHT_ACCENT':str(p),'THE
    '4729c04330': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14499 for preset,config in [(p,c) for p in CLASSIC for c in ({'CLASSIC_LIGHT_ACCENT':str(p),'THE
    'c50f817f2a': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14741 assert m.syscalls==[(4125,p,PAGE,7) for p in pages]+[s for p in pages for s in ((4147,p,PA
    '0fb5dd04ce': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14742 assert {a:m.get(a) for a in IMM_SITES}=={a:(w&0xffff0000|28 if IMM_SITES[a]=='pitch' else 
    'f90c48e783': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14744 m.call(address=load,args=(m.string('system_bar'),0,0,0),gap=0); assert len(m.syscalls)==3*
    'c1e3daff3e': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14747 assert gm.syscalls==[(4125,pages[0],PAGE,7),(4125,pages[1],PAGE,7),(4125,pages[0],PAGE,5)]
    'e36d3abbbe': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14755 assert [s[3] for s in gm.syscalls]==[7] and {a:gm.get(a) for a in IMM_SITES}==gbefore
    '74510bd7ad': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14760 assert gloaded('home_page',2)==['home_page'] and gloaded('home_page',1)==['ipod_home_page'
    '868eec3662': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14764 redirect('system_bar'); assert loaded('system_bar')==['ipod_system_bar'] and loaded('home_
    '3091791a7f': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14765 redirect('dialog/volume_dialog'); assert loaded('dialog/volume_dialog')==['dialog/ipod_vol
    '72e7c5a2a3': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14767 nm=Machine(); assert classic_light_boot(nm)==['classic-light_system_bar']
    '468b1add84': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14768 assert {nm.get(a)&0xffff for a,v in IMM_SITES.items() if v=='pitch'}=={32}; passed()
    '8349b5b269': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14770 nm=Machine(); tried=[]; assert classic_light_boot(nm,rowart='0',fail=lambda page:tried.app
    '13a7b1caa4': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14776 for fail,want in ((lambda page:True,290),(lambda page:False,294)):
    '134029dd4e': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14784 assert [(nm.text(c[1]),0x70000000<=c[1]<0x70010000) for c in nm.calls if c[0]=='stock_ui_l
    '1dde9bbfa5': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14793 assert style_color(pm,0xff000000,'bg_color')[1]==0xffffffff; passed()
    'ae5456ca42': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14809 assert [r[:4] for r in grows]==[(0,j,375,1) for j in range(25)]+[(0,24,375,1),(0,25,375,1)
    '954fb6a8eb': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14810 assert (grows[0][4],grows[24][4],grows[25][4],grows[26][4])==(color_t(0xffffff),color_t(0x
    '690d609ad7': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14811 assert all(a>=b for j in range(24) for a,b in zip(channels(grows[j][4]),channels(grows[j+1
    'dbb485976f': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14817 assert gdrows==[(0,0,375,25,color_t(0x1c1c1c)),(0,25,375,1,color_t(0x333333))],[(r[:4],hex
    '274c24a2ea': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14844 assert ps_bar(pshome,0)==('Q2 Pod',1,0)
    '908dbe3d56': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14845 assert ps_bar(pshome,2)==('Q2 Pod',1,'classic_light_play_l') and ps_bar(pshome,3)==('Q2 Po
    '352bd534ab': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14846 assert ps_bar(pssongs,2)==('Songs',1,'classic_light_play_l') and ps_bar(pssongs,0)==('Song
    '274c24a2ea.2': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14847 assert ps_bar(pshome,0)==('Q2 Pod',1,0); passed()
    '78231f6335': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14862 for bt_text,bt_face in (('Навстречу Ветру','bold'),('日本語','default'),('Songs','classic-lig
    '3a83596a54': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14929 assert bm.get(bw_['view_battery']+O['W_W'])==29 and bm.get(bw_['view_battery']+O['W_H'])==
    'cd74de1736': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14930 assert bm.get(bw_['img_bt']+O['W_Y'])==1 and bm.get(bw_['img_wifi']+O['W_Y'])&0xffffffff==
    'c587d0e468': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14931 assert bands[:LEVEL]==outline
    '5e224e0d47': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14933 assert bands[LEVEL:]==[(BX,y+1+j,12,1,color_t(c)) for j,c in enumerate(ROWS)]+SHADE+EMBOSS
    'db88085c12': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14936 assert dark==body_bands(LINE)+bands[LEVEL:-2]; passed()
    '3a10c52250': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14938 assert bands[LEVEL:]==[(BX,y+1+j,BW,1,color_t(c)) for j,c in enumerate(ROWS)]+SHADE+EMBOSS
    'f491898ac7': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14940 assert [b[:4] for b in bands[LEVEL:LEVEL+11]]==[(BX,y+1+j,BW,1) for j in range(11)] and 'c
    '8c187dcc88': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14941 assert bm.image_draws==[((0,0,BW,11),(BX,y+1,BW,11))],bm.image_draws
    'e1f8cc9c29': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14945 assert bands[LEVEL:LEVEL+11]==[(BX,y+1+j,BW,1,color_t(c)) for j,c in enumerate(ROWS)] and 
    '8c187dcc88.2': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14946 assert bm.image_draws==[((0,0,BW,11),(BX,y+1,BW,11))],bm.image_draws
    'c26e1c0a08': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14950 bm,bw_,bands=classic_light_battery_bar(3,'bar_battery','100%',state=2,cable=1); assert not
    '06036b048f': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14954 assert bands[LEVEL:]==[(BX,y+1,3,11,color_t(0xd9402e))]+SHADE+EMBOSS; passed()
    'd77d9fe2c4': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14956 assert [l['text'] for l in bm.letters]==['50%'] and bands[:LEVEL]!=outline; passed()
    '99fc62fe93': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14957 for mode in (2,3):  # Percent Inside (digits in the body), and the stored value that reads
    'f911c3fe3d': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14963 for lt,past in (('1',0xffffff),('0',0xffffff)):
    '71fb64b529': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14973 for status,eq in ((0,0),(2,0),(0,1),(2,1)):
    '927c293b21': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14980 for lt,mark in (('1','l'),('0','d')):
    '5e5ca7e295': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14984 assert image({},'classic_light_play_l',prep=classic_light)==[same,same] and image({'LIGHT'
    'd1c0c66090': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14990 assert image({'LIGHT':'1'},'classic_light_sort_bars',prep=classic_light,px=bars)==[barw(in
    'ecc63f3117': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14992 for v in ('lo','hi'):
    '03883fc6e3': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14994 assert image({'LIGHT':'1'},'classic_light_chevron',prep=classic_light,px=bars)==[barw(0xff
    'cf5477b737': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14997 assert image({},'bar_aac',prep=classic_light)==[ink,ink] and image({'THEME':'1'},'bar_aac'
    'd6f59b9947': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14999 assert image({'LIGHT':'0'},'bar_aac',prep=classic_light)==[white,white]; passed()
    '0f7a2571c2': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15005 assert cm.icons==[(317+25,24,(0,0,240,96))] and 'classic_light_chevron' in [cm.text(c[2]) 
    '6f5f05d622': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15006 cm.call(); cm.paint(cw); assert cm.icons==[(317+25,72-cm.get(cw+O['SCROLL_Y']),(0,0,240,96
    'f457523035': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15007 cm.touch(); cm.paint(cw); assert not cm.icons; passed()  # no selection, no chevron
    '7ef8be6118': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15008 assert image({},'list_into',prep=classic_light)==[bytes(8)+b'\xee'*4]*2; passed()
    'a3819af6db': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15021 for into_half in ('1','0'):  # Classic, both halves: the chevron alone, its box at screen 
    'b130f58ad6': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15135 assert [title_value(r) for r in dm.nodes[dv]['children']]==[('Theme','Classic'),('Status B
    '5dceccafd2': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15088 assert ('Single Press Scrub','Off') in [title_value(r) for r in dm.nodes[dv]['children']];
    '1b97b2b84b': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15091 for stored,word in (('0','List'),('1','Cover Flow')):
    '87219f38f4': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15100 assert [b[:5] for b in rm.bands]==ntick
    'd108428531': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15102 assert image({},'select',prep=classic_light)==image({},'unselect',prep=classic_light)==[by
    '78d0895ece': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15108 assert len(hm.icons)==1 and hm.icons[0][0]==168+25 and 'classic_light_chevron' in [hm.text
    'ec0dbd8a2f': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15611 assert [m.nodes[i]['image'] for i in marks]==['unselect','unselect','select','unselect'] a
    '7b5178656d': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15612 assert {geometry(m,i) for i in marks}=={(375-SET['EDGE']-50,0,50,32)},[geometry(m,i) for i
    '0071a2ce54': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15613 assert m.paint(view)==0 and m.selected(view)==2,m.selected(view)
    '0071a2ce54.2': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15617 assert m.paint(view)==0 and m.selected(view)==2,m.selected(view)
    '52a9a2d092': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15619 m.paint(w); assert m.selected(w)==2,m.selected(w)
    '60329d3e48': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15630 assert [m.nodes[i]['image'] for i in marks]==['unselect','select','unselect','unselect'] a
    'fa9fefaafc': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15631 m.paint(view); assert m.selected(view)==1,m.selected(view)
    'fa9fefaafc.2': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15633 m.paint(view); assert m.selected(view)==1,m.selected(view); passed()
    '6c308a66cf': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15645 m,view=settings(0x4c62ec,default=32,boot=classic_light_on); item,title,detail=stacked_row(
    'fd58aa37a3': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15647 assert hs[1]==64 and set(hs[:1]+hs[2:])=={32},hs
    '1d7e668407': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15651 m,view=settings(0x4c62ec); item,*_=stacked_row(m,view); assert lay(m,view)==0 and geometry
    '29a2d59a7e': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15651 m,view=settings(0x4c62ec); item,*_=stacked_row(m,view); assert lay(m,view)==0 and geometry
    '6c308a66cf.2': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15653 m,view=settings(0x4c62ec,default=32,boot=classic_light_on); item,title,detail=stacked_row(
    '7f5dffa791': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15656 m.nodes[b]['children'][:0]=[lead]; assert lay(m,view)==0 and geometry(m,item)[3]==64 and n
    '63d018b330': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15657 assert geometry(m,title)[0]==SET['TEXT_X']; passed()
    '6c308a66cf.3': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15660 m,view=settings(0x4c62ec,default=32,boot=classic_light_on); item,title,detail=stacked_row(
    '707c4c2140': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15666 assert not m.nodes[lead]['visible'] and m.nodes[trail]['visible'] and geometry(m,item)[3]=
    'ab58e79e1b': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15667 assert geometry(m,title)[0]==geometry(m,detail)[0]==SET['TEXT_X'],(geometry(m,title),SET['
    '76ba43554b': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15668 for classic in (0,2):  # Minimal's and Modern's; Classic's below (classic_light_boot)
    '0db6723159': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15839 assert [sk_rows[j] for j in range(52)]==[color_t(NB_TOP),color_t(0x27ade5)]+[color_t(stops
    'ce5ad76def': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15858 assert boxof(al)==(20,0,280,32) and boxof(ap)==(0,0,300,32) and boxof(asort)==(301,0,48,32
    'eaae8489ea': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15859 assert am.nodes[asort]['image']=='classic_light_sort_bars' and am.nodes[al]['style:normal:
    'ab6d76a5ba': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15861 am.word(al+O['W_H'],50); am.call(address=HOOKS['widget_on_paint_background'][0],args=(abar
    '0a22584090': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15863 assert boxof(al)==(20,0,280,32) and boxof(ap)==(0,0,300,32); passed()  # Recently Added's 
    '1dd4f6adfb': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15880 for light in ('1','0'):
    '37438c54fd': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15890 assert not sep_bands(song_list(classic_light_on,address=0x4a6a80)[0]),'Albums'
    'fef6c44c4a': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15891 assert not sep_bands(song_list(lambda k:k.config.update(THEME='1'))[0]),'Classic'
    '6beaa47377': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15892 for light in ('1','0'):
    '33569def72': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15901 for lthm,ly,lend in (('1',0,672-256),('1',32,672-224),('0',0,672-294),('2',0,672-294)):
    'b11f3353f0': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15945 for status in (0,2,0):
    'da9394c1d9': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:15987 for fname in ('list_folder','list_song'):
    '5d56b6c1f4': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16004 for theme_,square in (('1',1),('0',0),('2',0)):
    'd1b1a703fe': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16017 assert style_color(sk,0xffaaaaaa)[1]==0xffffffff and style_color(sk,0x80000000)[1]==0x80ff
    '89d47d90f8': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16021 for mlight,mwant in (('1',0xff6b6d6b),('0',0xff949294)):
    '3c057dbc04': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16044 assert {(b[0],b[2]) for b in nk.bands}=={(0,nk.get(nw+O['W_W']))} and np_loaded(nk)==['pla
    '4af680388a': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16046 assert lit(nl)==1 and half_of(nl)!=half_of(nk)
    'ed7c67984f': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16047 assert style_color(nl,0xff000000,'bg_color')[1]==0xffffffff and style_color(nl,0xffffffff)
    '379ba3118e': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16049 assert light_image({'LIGHT':'1'},'scover_wait0',False,prep=classic_light)[:4]==bytes([0,0,
    'a3a2b32171': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16064 assert lit(au)==1 and style_color(au,0xff000000,'bg_color')[1]==0xffffffff
    '8be7e3e5e2': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16067 assert lit(au)==0 and half_of(au)!=day and style_color(au,0xff000000,'bg_color')[1]==0xff0
    'cb53aa2336': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16078 m,view,rows=display({'THEME':'1'},setup=classic_light)
    '81801177f7': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16079 assert [row_text(r) for r in m.nodes[view]['children']]==['Theme: Classic','Status Bar: Th
    'e0cfd27827': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16083 for stored,name in ((None,'Classic Blue'),('7','Classic Blue'),('12','Classic Blue'),('4',
    'c894e3b98e': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16142 for value,name in ((0,'Graphite'),(1,'Crimson'),(2,'Tidal'),(3,'Champagne'),(4,'Cobalt'),(
    'a46a4d9b12': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16100 m,view,rows=display({},setup=classic_light); art=m.nodes[view]['children'][11+len(classic_
    '6890356cc7': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16100 m,view,rows=display({},setup=classic_light); art=m.nodes[view]['children'][11+len(classic_
    '81801177f7.2': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16101 assert [row_text(r) for r in m.nodes[view]['children']]==['Theme: Classic','Status Bar: Th
    '08a53a1cd5': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16102 assert m.config_reads[14:20]==[('/mnt/data/config.ini','IPOD',k,v) for k,v in (('STATUSBAR
    '3bf16d8289': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16105 assert art_boot({})==art_boot({'ROWART':'1'})==art_boot({'ROWART':'2'})==['classic-light_s
    '11022741e6': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16106 assert art_boot({'ROWART':'0'})==['classic-light-text_system_bar']
    '536aa048e3': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16111 m,view,_=display({},setup=classic_light); row=m.nodes[view]['children'][8+len(classic_rate
    '383e1f7409': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16111 m,view,_=display({},setup=classic_light); row=m.nodes[view]['children'][8+len(classic_rate
    '3ed161bb74': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16111 m,view,_=display({},setup=classic_light); row=m.nodes[view]['children'][8+len(classic_rate
    '8e3f18c4a7': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16112 assert row_text(row)=='Battery: Icon'
    'db2636f886': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16113 for value,name in ((1,'Percent'),(3,'Percent Inside'),(0,'Icon'),(1,'Percent')):
    '1f41d025c2': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16117 for stored in ('2',):
    '4b3b4b200e': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16124 for t in ('0','2'):  # Minimal and Modern: every value is its own (Classic's Icon + Percen
    '94f7a277a9': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16138 m,view,rows=display({'THEME':'1'}); f,ctx=m.handler(m.nodes[rows[3]]['children'][0],O['EVT
    'a477f3c544': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16138 m,view,rows=display({'THEME':'1'}); f,ctx=m.handler(m.nodes[rows[3]]['children'][0],O['EVT
    'db09a5833f': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16139 assert m.call(address=f,args=(ctx,m.event,0,0),gap=0)==0 and m.opened[-1]==('systemset/dis
    '28b16fc8c8': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16142 assert [row_text(r) for r in m.nodes[view]['children']]==['Minimal','Modern','Classic','Cl
    'a56e15e7f6': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16143 m,view,_=display({'THEME':'2'},sub=4); assert m.icons_set==['unselect','select','unselect'
    '7857848972': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16145 m,view,rows=display({}); pview=display_page(m,4); m.calls=[]
    '832e4ebbc0': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16147 writes=pick_theme(2); assert [(w[0],m.text(w[2])) for w in writes][:1]==[(2,'THEME')] and 
    'b5632ce2c1': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16147 writes=pick_theme(2); assert [(w[0],m.text(w[2])) for w in writes][:1]==[(2,'THEME')] and 
    '63c27df216': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16148 assert [m.nodes[m.nodes[m.nodes[r]['children'][0]]['children'][0]]['image'] for r in m.nod
    '033a3e377d': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16153 for answer,light,want in ((0,'0',[]),(10,'0',[(1,'THEME'),(1,'TIMETITLE'),(1,'LIGHT'),(9,'
    'a990dd0434': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16170 assert m.prompts==['Restart to apply?'] and not [c for c in m.calls if c[0]=='write_int_co
    'a904d752a3': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16171 for answer,want in ((0,[]),(10,[(0,'ROWART')])):
    '2401eef2d7': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16191 for i,key,label in ((3,'SHOWQ2POD','Show Wordmark'),(9+len(classic_rate),'HOMELIB','Librar
    'bcf5bd4d2d': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16200 for art,want in (('0',1),('1',0)):
    '1ca0b126aa': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16203 k=Machine(); assert [k.call(address=payload_syms['theme_restart'],args=(t,0,0,0),gap=0) fo
    '857a54b6a5': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16238 fk,fb,ft=font_row(classic_light,'Title')
    'bf12794819': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16239 assert [fk.nodes[ft][f'style:{s}:font_name'] for s in STATES]==['classic-light']*3 and [fk
    'b3b088370c': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16240 fk.calls=[]; native_row_layout(fk,fb); assert not [c for c in fk.calls if c[0]=='widget_se
    'fd26aa9608': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16240 fk.calls=[]; native_row_layout(fk,fb); assert not [c for c in fk.calls if c[0]=='widget_se
    'aa4cf517c8': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16240 fk.calls=[]; native_row_layout(fk,fb); assert not [c for c in fk.calls if c[0]=='widget_se
    'd85722930f': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16241 fk,fb,ft=font_row(classic_light,'Навстречу ветру'); assert [(fk.nodes[ft][f'style:{s}:font
    '1517353f27': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16241 fk,fb,ft=font_row(classic_light,'Навстречу ветру'); assert [(fk.nodes[ft][f'style:{s}:font
    '7bc1f1ab60': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16242 fk,fb,ft=font_row(classic_light,'Moscow Москва'); assert fk.nodes[ft]['style:normal:font_n
    '892db71293': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16242 fk,fb,ft=font_row(classic_light,'Moscow Москва'); assert fk.nodes[ft]['style:normal:font_n
    '8026238042': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16243 fk,fb,ft=font_row(classic_light,'日本語 Title'); assert fk.nodes[ft]['style:normal:font_name'
    'dfebf1bd7d': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16243 fk,fb,ft=font_row(classic_light,'日本語 Title'); assert fk.nodes[ft]['style:normal:font_name'
    '22458ab634': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16244 for setup in (None,lambda k: k.config.update(THEME=MODERN)):  # Minimal and Modern
    'e339bdb653': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16288 for setup,face in ((lambda k: k.config.update(THEME=MODERN),'default'),(classic_light,'cla
    'ac97b6086a': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16295 for setup,face in ((classic_light,'classic-light'),(lambda k: None,'default'),(lambda k: k
    '0b91f21f03': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16317 for config,listw,roww,shown in (({'HOME':'1'},375,O['HOME_FULL_ROW'],0),({},O['HOME_SPLIT_
    '9585f2ca3d': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16323 for light,paper in (('1',0xffffffff),('0',0xff000000)):
    'd7f4dc6863': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16997 m=classic_light_home(); lib=named(m,m.top,'list_view_homelib'); lview=named(m,m.top,'scrol
    'a8633bce4f': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:16998 sets=named(m,m.top,'list_view_homeset'); assert not m.nodes[lib]['visible'] and m.nodes[li
    '4520f6257d': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17002 assert ltitled()=='Q2 Pod'
    '77196ff0dd': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17007 m.nodes[lview]['children']=lrows
    'c0c3caab46': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17008 f,ctx=m.handler(named(m,m.top,'img_library'),O['EVT_CLICK']); assert f==payload_syms['home
    '26e79705af': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17008 f,ctx=m.handler(named(m,m.top,'img_library'),O['EVT_CLICK']); assert f==payload_syms['home
    'b0fbf8b8e1': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17010 assert next(c for c in m.calls if c[0]=='stock_localmusic')[1]==lib and next(c for c in m.
    '0dc95f049f': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17011 assert next(c for c in m.calls if c[0]=='widget_off_by_ctx')[1:3]==(lib,lib) and next(c fo
    'c28d07b691': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17012 assert m.nodes[lib]['visible'] and m.nodes[lib]['sensitive']==1 and not m.nodes[lst]['visi
    'bd78e0856e': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17013 for r in m.nodes[lview]['children']:
    'e1c61429f0': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17016 assert ltitled()=='Library'; passed()
    '1de9e6b89f': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17017 m.calls=[]; assert m.call(O['KEY_RETURN'])==11 and m.nodes[lst]['visible'] and not m.nodes
    '75bca0d582': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17018 f,ctx=m.handler(named(m,m.top,'img_settings'),O['EVT_CLICK']); m.call(address=f,args=(ctx,
    'b65f951f58': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17018 f,ctx=m.handler(named(m,m.top,'img_settings'),O['EVT_CLICK']); m.call(address=f,args=(ctx,
    '4520f6257d.2': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17019 m.call(O['KEY_RETURN']); assert ltitled()=='Q2 Pod'
    '79715657c2': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17021 lbefore=list(m.nodes[lview]['children']); m.calls=[]; f,ctx=m.handler(named(m,m.top,'img_l
    'c0c3caab46.2': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17021 lbefore=list(m.nodes[lview]['children']); m.calls=[]; f,ctx=m.handler(named(m,m.top,'img_l
    '3279e23861': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17022 assert m.nodes[lview]['children']==lbefore and len(lbefore)==20 and any(c[0]=='stock_local
    '3a79e008f0': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17023 assert m.nodes[lib]['visible'] and ltitled()=='Library'
    '0855bac06c': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17024 for r in lbefore:
    '26fd422363': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17026 m.call(O['KEY_RETURN']); assert m.nodes[lst]['visible'] and ltitled()=='Q2 Pod'; passed()
    'b0d39d12bd': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17027 for mode in ('1','2'):
    'd7f4dc6863.2': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17032 CONFIG['HOMELIB']='0'; m=classic_light_home(); del CONFIG['HOMELIB']
    'c0c3caab46.3': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17033 f,ctx=m.handler(named(m,m.top,'img_library'),O['EVT_CLICK']); m.calls=[]; m.call(address=f
    '6d3ab55b06': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17034 assert any(c[0]=='on_home_music_onclick' for c in m.calls) and not any(c[0]=='stock_localm
    'b1027c6057': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17123 pane_cases()
    '01b3fffae3': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17391 for pt_ in ('0',):
    '611f115670': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17678 set_value(m,SITES[0x539060],60); set_value(m,SITES[0x539198],6)
    'ec8b554488': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17678 set_value(m,SITES[0x539060],60); set_value(m,SITES[0x539198],6)
    '43aa56c88a': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17681 assert m.call(address=HOOKS['localmusic_page_init'][0],args=(m.top,5,0,0),gap=0)==0
    '2eebf6b01d': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17682 button=m.nodes[m.nodes[view]['children'][0]]['children'][0]; icon=m.nodes[button]['childre
    'ffa43be08a': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17682 button=m.nodes[m.nodes[view]['children'][0]]['children'][0]; icon=m.nodes[button]['childre
    '3215d688bc': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17683 assert m.get(button+O['W_H'])==60 and m.get(icon+O['W_X'])==6; passed()
    '37a340ae5d': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17687 for lra,lalbum in (('0',32),('1',52)):
    '34ac4855fc': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17712 for lra in ('0','1'):
    'aee48b21c0': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17722 for lra in ('1','0'):
    'bf774ca8a2': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:17729 assert lm.call(address=HOOKS['localmusic_page_init'][0],args=(lm.top,5,0,0),gap=0)==0
    # Minimal's and Modern's accent rows run after Classic's accent check (patch.py's 'for preset in range(4)')
    # fails part-way: they pass on their own (GAPS_FROM past it) and fail only after it, so they wait with it
    '897d85e064': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14251 for light in '01':
    '53de3f117f': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14256 begin(m,w); begin(m,rows[0]); assert style_color(m,0xffaaaaaa)[1]==0xffaaaaaa
    '53de3f117f.2': 'Classic and the theme engine on its own geometry set (1.6.7; Classic unported)',  # patch.py:14257 end(m,rows[0]); begin(m,rows[1]); assert style_color(m,0xffaaaaaa)[1]==0xffaaaaaa
}
