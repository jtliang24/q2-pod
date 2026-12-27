"""Extra V2.3 scenarios, executed in patch.py's MIPS harness namespace."""
# Configuration changes the Q2 Pod page beneath it, using persistent service ids. Tidal's Home
# row has no switch; Configuration itself always remains visible.
m=AppMachine(); card_app(m,'deezer','name=Deezer\n')
rows=streaming(m); lib=m.top
m.nodes[m.wm]=dict(type='window_manager',name='',children=[lib],visible=1)  # settings.c svc_toggle finds the page by window
m.click(rows['Configuration']); m.page=m.top
assert m.labels()==['Configuration','Tidal Cache: 2 GB','Stop Streaming Services','Tidal Downloads: Newest','Deezer','Soulseek','Tidal Downloads','AirPlay'],m.labels()
def order(): m.row(2); return m.labels()[3],[(c[1],m.text(c[2]),m.text(c[3])) for c in m.calls if c[0]=='write_int_config'][-1]
assert [order(),order()]==[('Tidal Downloads: Title',(1,'Q2POD','TIDALTITLE')),('Tidal Downloads: Newest',(0,'Q2POD','TIDALTITLE'))]; passed()
# Tidal Downloads by its own key, which moves no other row; an AirPlay hidden before it had a switch stays hidden.
m.row(5); assert m.config['STREAMHIDE']=='DOWNLOADS' and [l for l in rows if not m.nodes[rows[l]]['visible']]==['Tidal Downloads']
m.row(5); assert m.config['STREAMHIDE']=='' and all(m.nodes[r]['visible'] for r in rows.values()); passed()
for index,key,label in ((3,'deezer','Deezer'),(6,'AIRPLAY','AirPlay')):
    m.row(index)
    assert key in m.config['STREAMHIDE'].split(',') and not m.nodes[rows[label]]['visible'], (key,m.config,m.nodes[rows[label]])
    switch=m.nodes[m.rows()[index]]['children'][-1]
    assert m.nodes[switch]['image']==NAMES['ICON_SWITCH_OFF']
assert m.nodes[rows['Configuration']]['visible']
saved=dict(m.config); m.close(); m.top=lib; m.click(rows['Configuration']); m.page=m.top
assert m.config==saved and m.nodes[m.nodes[m.rows()[3]]['children'][-1]]['image']==NAMES['ICON_SWITCH_OFF']; passed()
# A fresh payload instance models reboot; adding another app cannot shift the hidden app's key.
n=AppMachine(); card_app(n,'deezer','name=Deezer\n'); card_app(n,'aaa','name=AAA\n'); n.config.update(saved)
rows2=streaming(n)
assert all(not n.nodes[rows2[label]]['visible'] for label in ('Deezer','AirPlay'))
assert n.nodes[rows2['AAA']]['visible'] and n.nodes[rows2['Configuration']]['visible']; passed()
m.row(3); assert m.nodes[rows['Deezer']]['visible'] and 'deezer' not in m.config['STREAMHIDE'].split(','); passed()
# Memory housekeeping has no job beyond dropping caches: the patched native entry returns
# before opening any file or scheduling a periodic wake.
m=Machine(); assert m.call(address=0x50bee0,args=(0,0,0,0),gap=0)==0 and not m.calls; passed()
# The status poll stretches only while dark and quiet. Cover workers stretch whenever dark;
# waking restores their original pace, and already-long waits stay long.
for quiet,lit in ((0,1),(0,0),(1,0),(1,1)):
    m=Machine(); m.mock('usleep@GLIBC_2.0'); m.word(payload_syms['dark_quiet'],quiet); m.byte(syms['g_backlight_status'],lit)
    for name,on in (('ringnav_dark_usleep',quiet),('ringnav_dark_cover_usleep',not lit)):
        for delay in (50000,200000,2000000):
            m.call(address=payload_syms[name],args=(delay,0,0,0),gap=0)
            assert [c[1] for c in m.calls if c[0].startswith('usleep')]==[max(delay,O['DARK_POLL_US']) if on else delay]
    passed()
# V2.3's Tidal launcher creates a worker on demand. There is no idle boot worker needing a
# semaphore post. Execute the real launcher with only network/thread endpoints mocked.
class NativeTidal(QueueMachine):
    def __init__(self,online):
        super().__init__(); self.online=online; self.lifecycle=[]
        for name in ('networkGetConnectStatus','mclGetPlayPos','tidal_playurl','pthread_cancel@GLIBC_2.0',
                     'pthread_join@GLIBC_2.0','pthread_create@GLIBC_2.2','pthread_detach@GLIBC_2.0'):
            self.handlers[syms[name]]='nt:'+name
    def hook(self,u,address,size,unused):
        name=self.handlers.get(address,'')
        if not name.startswith('nt:'): return super().hook(u,address,size,unused)
        name=name[3:]; a,b,c,d=[u.reg_read(r) for r in REGS]; ret=0
        if name=='networkGetConnectStatus': ret=self.online
        elif name=='mclGetPlayPos': ret=0
        elif name.startswith('pthread_create'):
            assert c==0x51dd38 and d==self.items(self.get(syms['mcl_pdeqplaylist']))[0]
            self.word(a,77); self.lifecycle.append('create')
        elif name.startswith('pthread_detach'): assert a==77; self.lifecycle.append('detach')
        elif name.startswith('pthread_cancel'): self.lifecycle.append('cancel')
        elif name.startswith('pthread_join'): self.lifecycle.append('join')
        self.returns(ret,clobber=True)
m=NativeTidal(0); m.call(address=syms['get_tidal_trackurl'],args=(0,0,0,0),gap=0); assert not m.lifecycle; passed()
m=NativeTidal(1); m.call(address=syms['get_tidal_trackurl'],args=(0,0,0,0),gap=0)
assert m.lifecycle==['create','detach']; m.lifecycle=[]
m.call(address=syms['get_tidal_trackurl'],args=(0,0,0,0),gap=0)
assert m.lifecycle==['cancel','join','create','detach']; passed()
# Downloaded cover saving keeps stock's native thumbnail return, resolves the search's song,
# writes atomically beside it, and leaves CUE tracks and failures to stock.
class CoverSave(LyricSaveMachine):
    def __init__(self,**rec):
        super().__init__({'/tmp/accepted.jpg':b'jpeg'}); self.thumb=1
        r=self.playing()
        for off,v in dict(REC_NAME='01 Yellow.flac',REC_PATH='/mnt/mmc/Coldplay/01 Yellow.flac',**rec).items():
            self.word(r+O[off],self.string(v) if isinstance(v,str) else v)
        self.handlers[syms['toolsThumbSpecCover']]='cv:thumb'; self.handlers[syms['online_getkeyword_info']]='cv:key'
    def hook(self,u,address,size,unused):
        name=self.handlers.get(address,'')
        if name=='cv:thumb': return self.returns(self.thumb,clobber=True)
        if name=='cv:key':
            u.mem_write(u.reg_read(REGS[0]),b'01 Yellow.flac\0'); return self.returns(0,clobber=True)
        return super().hook(u,address,size,unused)
    def save_cover(self):
        return self.call(address=payload_syms['m1plus_cover_save'],args=(self.string('/tmp/source'),self.string('/tmp/accepted.jpg'),254,254),gap=0)
m=CoverSave(); assert m.save_cover()==1 and m.files['/mnt/mmc/Coldplay/01 Yellow.jpg']==b'jpeg'; passed()
m=CoverSave(REC_CUE_END=90); assert m.save_cover()==1 and '/mnt/mmc/Coldplay/01 Yellow.jpg' not in m.files; passed()
m=CoverSave(); m.thumb=0; assert m.save_cover()==0 and '/mnt/mmc/Coldplay/01 Yellow.jpg' not in m.files; passed()
m=CoverSave(); m.fail_write=True; assert m.save_cover()==1 and '/mnt/mmc/Coldplay/01 Yellow.jpg' not in m.files; passed()
# A failed external read, empty replacement or malformed timestamp preserves stock's usable list.
for data in (None,b'',b'[00:bad]broken\n'):
    m=LrcMachine(path='/mnt/mmc/fallback.lrc',files={} if data is None else {'/mnt/mmc/fallback.lrc':data},lrc=[(3,'Stock fallback')])
    assert m.load()==1 and m.lines==[(3,'Stock fallback')]; passed()
# A failed thread start leaves no stuck progress state; a later press can start the job.
class AlbumNoThread(AlbumLyricsMachine):
    refuse=True
    def hook(self,u,address,size,unused):
        if address==syms['pthread_create@GLIBC_2.2'] and self.refuse: return self.returns(1,clobber=True)
        return super().hook(u,address,size,unused)
m=AlbumNoThread(); row=m.more()[5]; m.found=[m.song('T1')]
f,ctx=m.handler(row,O['EVT_CLICK']); m.call(address=f,args=(ctx,m.event,0,0),gap=0)
assert not m.threads and m.toasts[-1][3]=="Can't start the download"; passed()
m.refuse=False; m.call(address=f,args=(ctx,m.event,0,0),gap=0)
assert len(m.threads)==1; passed()

# Native empty-default semantics: a missing STREAMHIDE key does not write the output buffer.
# Poison the stack first so zero-initialized emulator memory cannot conceal an uninitialized read.
class MissingStreamHide(AppMachine):
    def hook(self,u,address,size,unused):
        if self.handlers.get(address)=='toolsReadConfig' and self.text(u.reg_read(REGS[2]))=='STREAMHIDE' and 'STREAMHIDE' not in self.config:
            return self.returns(0,clobber=True)
        return super().hook(u,address,size,unused)
m=MissingStreamHide(); m.u.mem_write(0x70000000,b'\xa5'*0x10000)
rows=streaming(m); assert m.nodes[rows['AirPlay']]['visible']
m.nodes[m.wm]=dict(type='window_manager',name='',children=[m.top],visible=1)
m.click(rows['Configuration']); m.page=m.top; m.row(m.labels().index('AirPlay')-1)
assert m.config['STREAMHIDE']=='AIRPLAY' and not m.nodes[rows['AirPlay']]['visible']; passed()

# Execute V2.3's complete CUE parser with byte-oriented stdio mocks. Its eighth conversion
# is a shared jalr (the seven direct calls alone miss Windows-1252 track titles).
class CueNative(TagTextMachine):
    def __init__(self,data):
        super().__init__(); self.data=data; self.at=0; self.records=[]; self.ptrs=[]; self.conversions=[]
        for name in ('fopen','fread','fclose','fgets','feof','ferror','ftell','fseek'):
            self.handlers[syms[name+('@GLIBC_2.2' if name in ('fopen','fclose') else '@GLIBC_2.0')]]='cf:'+name
        self.handlers[syms['_deque_push_back']]='cf:push'; self.handlers[syms['deque_size']]='cf:size'; self.handlers[syms['deque_at']]='cf:at'
        self.mock('toolsFreeStSongInfo','strstr@GLIBC_2.0','strchr@GLIBC_2.0','strcat@GLIBC_2.0','sprintf@GLIBC_2.0')
    def hook(self,u,address,size,unused):
        name=self.handlers.get(address,''); a,b,c,d=[u.reg_read(r) for r in REGS]; ret=0
        if name=='strcat@GLIBC_2.0':
            u.mem_write(a,self.raw(a)+self.raw(b)+bytes([0])); return self.returns(a,clobber=True)
        if name=='strchr@GLIBC_2.0':
            at=self.raw(a).find(bytes([b&255])); return self.returns(a+at if at>=0 else 0,clobber=True)
        if name=='strstr@GLIBC_2.0':
            at=self.raw(a).find(self.raw(b)); return self.returns(a+at if at>=0 else 0,clobber=True)
        if name=='snprintf@GLIBC_2.0' and self.raw(c)==b'%s':
            data=self.raw(d); u.mem_write(a,data[:b-1]+bytes([0])); return self.returns(len(data),clobber=True)
        if name=='t:iconv': self.conversions.append((self.raw(a),self.text(b),self.text(c)))
        if not name.startswith('cf:'): return super().hook(u,address,size,unused)
        name=name[3:]
        if name=='fopen': self.at=0; ret=0x1170000
        elif name=='fread':
            data=self.data[self.at:self.at+b*c]; self.at+=len(data); u.mem_write(a,data); ret=len(data)//b
        elif name=='fgets':
            if self.at<len(self.data):
                end=min(self.data.find(b'\n',self.at)+1 or len(self.data),self.at+b-1)
                data=self.data[self.at:end]; self.at=end; u.mem_write(a,data+b'\0'); ret=a
        elif name=='feof': ret=int(self.at>=len(self.data))
        elif name=='ftell': ret=self.at
        elif name=='fseek': self.at=(0 if c==0 else self.at if c==1 else len(self.data))+signed(b)
        elif name=='size': ret=len(self.records)
        elif name=='at': ret=self.ptrs[b] if b<len(self.ptrs) else 0
        elif name=='push':
            ptr=self.alloc(0x58); u.mem_write(ptr,bytes(u.mem_read(b,0x58))); self.ptrs.append(ptr)
            self.records.append({k:self.raw(self.get(b+O[k])) for k in ('REC_NAME','REC_TITLE','REC_ARTIST','REC_ALBUM') if self.get(b+O[k])})
        self.returns(ret,clobber=True)

def native_cue(title,artist,album,encoding,old_indirect=False):
    data=(f'PERFORMER "{artist}"\nTITLE "{album}"\nFILE "04 Cue.flac" WAVE\n  TRACK 01 AUDIO\n    TITLE "{title}"\n    INDEX 01 00:00:00\n').encode(encoding)
    m=CueNative(data)
    if old_indirect: m.word(0x5ebac0,0x0320f809)
    assert m.call(address=0x5eabdc,args=(m.string('/mnt/mmc/test'),m.string('/mnt/mmc/test/04 Cue.cue'),m.string('04 Cue.flac'),0),gap=0,count=5000000)==1
    assert len(m.records)==1
    return m
for title,artist,album,encoding in [('Canção','Beyoncé’s','Café “Hi” €','cp1252'),('Ñandú','Artist','Álbum','utf-8'),('晴天','周杰伦','叶惠美','gbk')]:
    m=native_cue(title,artist,album,encoding)
    assert m.records[0]['REC_TITLE'].decode()==title,m.records
    assert m.records[0]['REC_ARTIST'].decode().strip()==artist,m.records
    assert m.records[0]['REC_ALBUM'].decode().strip()==album,m.records
    passed()
m=native_cue('Canção','Artist','Album','cp1252',True)
assert m.records[0]['REC_TITLE'].decode()=='Can玢o' and m.conversions; passed()  # old site reproduces the device fault
