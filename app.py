"""CYBER V.0.3 — offline desktop media studio."""
from __future__ import annotations
import os
from pathlib import Path
import platform
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import customtkinter as ctk
from engine import ROOT, VERSION, FORMATS, MEDIA_EXTENSIONS, Options, parse_time, find_engine, set_ffmpeg_directory, engine_data_dir
from jobs import JobQueue, TERMINAL, time_label

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    DnDBase = TkinterDnD.DnDWrapper
except ImportError:
    TkinterDnD = None
    class DnDBase: pass

BG = '#20242a'
PANEL = '#2a3038'
BORDER = '#3c4653'
BLUE = '#347ee7'
HOVER = '#2868c6'
MUTED = '#aebac9'
WHITE = '#f3f6fc'
DEFAULT_FOLDER = Path.home() / 'Videos' / 'CYBER'
ctk.set_appearance_mode('dark')
ctk.set_default_color_theme('blue')


class Cyber(ctk.CTk,DnDBase):
    def __init__(self):
        super().__init__(fg_color=BG)
        self.title(f'CYBER V.{VERSION}')
        self.geometry('1060x740')
        self.minsize(820,570)
        self.protocol('WM_DELETE_WINDOW',self.close)
        self.queue = JobQueue()
        self.files: list[Path] = []
        self.play_files: list[Path] = []
        self.vlc = self.instance = self.player = None
        self.dll_dir = None
        self.fullscreen = None
        self.current_media: Path | None = None
        self.seek_drag = False
        self.dnd = False
        if TkinterDnD:
            try:
                self.TkdndVersion = TkinterDnD._require(self)
                self.dnd = True
            except Exception: pass
        self.configure_tree()
        self.grid_columnconfigure(0,weight=1)
        self.grid_rowconfigure(1,weight=1)
        header = ctk.CTkFrame(self,fg_color=BG,corner_radius=0)
        header.grid(row=0,column=0,sticky='ew',padx=18,pady=(14,3))
        ctk.CTkLabel(header,text='CYBER',font=('Segoe UI',34,'bold'),text_color=WHITE).pack()
        ctk.CTkLabel(header,text=f'V.{VERSION}  •  Media Converter',font=('Segoe UI',12),text_color=MUTED).pack()
        self.tabs = ctk.CTkTabview(self,fg_color=PANEL,corner_radius=10,
            segmented_button_fg_color='#15191e',segmented_button_selected_color=BLUE,
            segmented_button_selected_hover_color=HOVER,segmented_button_unselected_color='#222830',
            segmented_button_unselected_hover_color='#384250',text_color=WHITE)
        self.tabs.grid(row=1,column=0,sticky='nsew',padx=16,pady=5)
        for tab in ('Download','Convert','Activity','Play'):
            self.tabs.add(tab)
        self.tabs.set('Convert')
        self.make_download()
        self.make_convert()
        self.make_activity()
        self.make_play()
        footer = ctk.CTkFrame(self,fg_color=BG)
        footer.grid(row=2,column=0,sticky='ew',padx=20,pady=(3,10))
        self.engine_label = ctk.CTkLabel(footer,text='',text_color=MUTED,font=('Segoe UI',11))
        self.engine_label.pack(side='left')
        self.engine_btn = self.button(footer,'Install media engines',self.install_engines,secondary=True,width=150)
        self.engine_btn.pack(side='right')
        self.button(footer,'Locate FFmpeg',self.locate_ffmpeg,secondary=True,width=110).pack(side='right',padx=(0,6))
        self.refresh_engines()
        self.refresh_activity()
        self.after(300,self.poll)
        self.after(1000,self.play_tick)

    def configure_tree(self):
        s=ttk.Style(self)
        s.theme_use('clam')
        s.configure('Treeview',background='#222830',foreground=WHITE,fieldbackground='#222830',rowheight=30,borderwidth=0,font=('Segoe UI',10))
        s.configure('Treeview.Heading',background='#39434f',foreground=WHITE,font=('Segoe UI',10,'bold'),relief='flat')
        s.map('Treeview',background=[('selected','#3472bb')],foreground=[('selected','white')])
        s.map('Treeview.Heading',background=[('active','#4b5969')])

    def button(self,parent,text,fn,secondary=False,width=112):
        return ctk.CTkButton(parent,text=text,command=fn,width=width,height=34,corner_radius=6,
            fg_color='#404b59' if secondary else BLUE,hover_color='#4c5a6b' if secondary else HOVER)

    def heading(self,parent,title,description):
        ctk.CTkLabel(parent,text=title,font=('Segoe UI',21,'bold'),text_color=WHITE,anchor='w').pack(fill='x',padx=15,pady=(12,0))
        ctk.CTkLabel(parent,text=description,text_color=MUTED,anchor='w',font=('Segoe UI',12)).pack(fill='x',padx=15,pady=(0,8))

    def scroll(self,tab):
        frame=ctk.CTkScrollableFrame(tab,fg_color=PANEL,corner_radius=0)
        frame.pack(fill='both',expand=True,padx=7,pady=4)
        return frame

    def row(self,parent):
        row=ctk.CTkFrame(parent,fg_color='transparent')
        row.pack(fill='x',padx=14,pady=5)
        return row

    def field(self,parent,label,var,browse=None,placeholder=None):
        row=self.row(parent)
        ctk.CTkLabel(row,text=label,width=144,anchor='w',text_color=WHITE).pack(side='left')
        e=ctk.CTkEntry(row,textvariable=var,placeholder_text=placeholder or '',height=35,border_color=BORDER)
        e.pack(side='left',fill='x',expand=True)
        if browse: self.button(row,'Browse',browse,True,84).pack(side='left',padx=(8,0))
        return e

    def choice(self,parent,label,var,values,callback=None):
        row=self.row(parent)
        ctk.CTkLabel(row,text=label,width=144,anchor='w',text_color=WHITE).pack(side='left')
        menu=ctk.CTkOptionMenu(row,variable=var,values=values,fg_color='#3a4655',button_color='#526272',button_hover_color=BLUE,
            height=35,command=callback)
        menu.pack(side='left',fill='x',expand=True)
        return menu

    def browse_dir(self,var):
        folder=filedialog.askdirectory(initialdir=str(Path.home()))
        if folder: var.set(folder)

    def make_download(self):
        f=self.scroll(self.tabs.tab('Download'))
        self.heading(f,'Download media','Save a media URL you own or have permission to download.')
        self.download_url=tk.StringVar()
        r=self.row(f)
        ctk.CTkLabel(r,text='Media URL',width=144,anchor='w').pack(side='left')
        ctk.CTkEntry(r,textvariable=self.download_url,placeholder_text='https://…',height=36,border_color=BORDER).pack(side='left',fill='x',expand=True)
        self.button(r,'Paste URL',self.paste_url,True,88).pack(side='left',padx=(8,0))
        self.download_quality=tk.StringVar(value='Best available')
        self.choice(f,'Quality',self.download_quality,['Best available','1080p','720p','480p'])
        self.download_dir=tk.StringVar(value=str(DEFAULT_FOLDER))
        self.field(f,'Save to',self.download_dir,lambda:self.browse_dir(self.download_dir))
        self.convert_after=tk.BooleanVar(value=False)
        r=self.row(f)
        ctk.CTkCheckBox(r,text='Convert automatically after download',variable=self.convert_after).pack(side='left')
        self.download_format=tk.StringVar(value='MP4 (H.264)')
        self.choice(f,'Convert to',self.download_format,list(FORMATS))
        self.authorized=tk.BooleanVar(value=False)
        r=self.row(f)
        ctk.CTkCheckBox(r,text='I own this media or have permission to download it.',variable=self.authorized).pack(side='left')
        r=self.row(f)
        self.button(r,'Download',self.submit_download,width=150).pack(side='right')
        ctk.CTkLabel(r,text='Internet required for downloads only.',text_color=MUTED).pack(side='left')
        ctk.CTkLabel(f,text='Some sites may restrict downloads. CYBER does not bypass DRM or access restrictions.',text_color=MUTED,wraplength=650,justify='left').pack(anchor='w',padx=14,pady=15)

    def paste_url(self):
        try:self.download_url.set(self.clipboard_get().strip())
        except tk.TclError:pass

    def submit_download(self):
        try:
            if not self.authorized.get(): raise ValueError('Confirm that you have permission to download this media.')
            if not find_engine('ffmpeg') or not find_engine('ffprobe'):
                if messagebox.askyesno('FFmpeg required','The bundled FFmpeg engine is missing. Repair it now? (Repair needs internet.)',parent=self):
                    self.install_engines()
                return
            url=self.download_url.get().strip()
            destination=self.destination(self.download_dir)
            auto=Options(preset=self.download_format.get()) if self.convert_after.get() else None
            self.queue.download(url,destination,self.download_quality.get(),auto)
            self.tabs.set('Activity')
        except (ValueError,OSError) as exc:
            messagebox.showerror('Download',str(exc),parent=self)

    def make_convert(self):
        f=self.scroll(self.tabs.tab('Convert'))
        self.heading(f,'Convert files','Add media files, choose an output format, then convert.')
        listbox=ctk.CTkFrame(f,fg_color='#222830',border_width=1,border_color=BORDER,corner_radius=7)
        listbox.pack(fill='x',padx=14,pady=4)
        self.file_list=tk.Listbox(listbox,selectmode=tk.EXTENDED,height=4,bg='#222830',fg=WHITE,relief='flat',highlightthickness=0,selectbackground='#3472bb',font=('Segoe UI',10))
        self.file_list.pack(fill='x',expand=True,padx=7,pady=5)
        if self.dnd:
            for target in [self.file_list,listbox]:
                target.drop_target_register(DND_FILES)
                target.dnd_bind('<<Drop>>',self.drop_files)
        r=self.row(f)
        self.button(r,'Add files',self.add_files,width=108).pack(side='left')
        self.button(r,'Remove',self.remove_files,True,88).pack(side='left',padx=6)
        self.button(r,'Clear',self.clear_files,True,74).pack(side='left')
        self.file_count=ctk.CTkLabel(r,text='0 files',text_color=MUTED)
        self.file_count.pack(side='right')
        self.out_format=tk.StringVar(value='MP4 (H.264)')
        self.choice(f,'Output format',self.out_format,list(FORMATS),lambda _:self.sync_advanced())
        self.quality=tk.StringVar(value='Balanced')
        self.choice(f,'Quality',self.quality,['High','Balanced','Small file','Custom'],lambda _:self.sync_advanced())
        self.convert_dir=tk.StringVar(value=str(DEFAULT_FOLDER))
        self.field(f,'Save to',self.convert_dir,lambda:self.browse_dir(self.convert_dir))
        self.resolution=tk.StringVar(value='Original')
        self.choice(f,'Resolution',self.resolution,['Original','2160p','1080p','720p','480p','360p','240p'])
        self.speed=tk.StringVar(value='Fast')
        self.choice(f,'Encoding speed',self.speed,['Fast','Balanced','Smallest'])
        r=self.row(f)
        self.volume=tk.IntVar(value=100)
        ctk.CTkLabel(r,text='Volume',width=144,anchor='w').pack(side='left')
        self.vol_text=ctk.CTkLabel(r,text='100%',width=60)
        self.vol_text.pack(side='right')
        ctk.CTkSlider(r,from_=0,to=200,number_of_steps=200,variable=self.volume,command=lambda v:self.vol_text.configure(text=f'{int(v)}%')).pack(side='left',fill='x',expand=True,padx=(0,12))
        r=self.row(f)
        self.trim_start=tk.StringVar(); self.trim_end=tk.StringVar()
        ctk.CTkLabel(r,text='Trim (optional)',width=144,anchor='w').pack(side='left')
        ctk.CTkEntry(r,textvariable=self.trim_start,placeholder_text='Start (HH:MM:SS)',width=155).pack(side='left',fill='x',expand=True)
        ctk.CTkLabel(r,text='to').pack(side='left',padx=9)
        ctk.CTkEntry(r,textvariable=self.trim_end,placeholder_text='End (HH:MM:SS)',width=155).pack(side='left',fill='x',expand=True)
        self.advanced=ctk.CTkFrame(f,fg_color='#252b32',corner_radius=6)
        self.advanced.pack(fill='x',padx=14,pady=6)
        self.fps=tk.StringVar(); self.bitrate=tk.StringVar(); self.crf=tk.StringVar(value='23'); self.audio_bitrate=tk.StringVar(value='192')
        self.fps_entry=self.field(self.advanced,'Frame rate (fps)',self.fps,placeholder='Original')
        self.bitrate_entry=self.field(self.advanced,'Video kbps',self.bitrate,placeholder='Automatic (quality based)')
        self.crf_entry=self.field(self.advanced,'H.264 CRF (0–51)',self.crf)
        self.audio_entry=self.field(self.advanced,'Audio kbps',self.audio_bitrate)
        self.sync_advanced()
        r=self.row(f)
        ctk.CTkLabel(r,text='Original files are always kept.',text_color=MUTED).pack(side='left')
        self.button(r,'Convert files',self.submit_convert,width=154).pack(side='right',pady=5)

    def sync_advanced(self):
        if not hasattr(self,'fps_entry'): return
        state='normal' if self.quality.get()=='Custom' else 'disabled'
        for entry in (self.fps_entry,self.bitrate_entry,self.crf_entry,self.audio_entry):
            entry.configure(state=state)

    def add_files(self):
        self.append_files(filedialog.askopenfilenames(title='Choose media files',filetypes=[('Media files',' '.join('*'+ext for ext in sorted(MEDIA_EXTENSIONS))),('All files','*.*')]))

    def drop_files(self,event):
        self.append_files(self.tk.splitlist(event.data))
        return 'copy'

    def append_files(self,paths):
        for path in paths:
            p=Path(path).expanduser()
            if p.is_file() and p not in self.files:
                self.files.append(p)
        self.render_files()

    def render_files(self):
        self.file_list.delete(0,'end')
        for p in self.files: self.file_list.insert('end',p.name+'   —   '+str(p.parent))
        self.file_count.configure(text=f'{len(self.files)} file'+('s' if len(self.files)!=1 else ''))

    def remove_files(self):
        for index in reversed(self.file_list.curselection()): del self.files[index]
        self.render_files()

    def clear_files(self):
        self.files.clear();self.render_files()

    def destination(self,var):
        p=var.get().strip()
        if not p: raise ValueError('Choose an output folder.')
        result=Path(p).expanduser().resolve()
        result.mkdir(parents=True,exist_ok=True)
        return result

    def submit_convert(self):
        try:
            if not self.files: raise ValueError('Add at least one media file.')
            custom=self.quality.get()=='Custom'
            opt=Options(preset=self.out_format.get(),quality=self.quality.get(),resolution=self.resolution.get(),
                speed=self.speed.get(),volume=int(self.volume.get()),start=parse_time(self.trim_start.get()),end=parse_time(self.trim_end.get()),
                fps=int(self.fps.get()) if custom and self.fps.get().strip() else None,
                bitrate=int(self.bitrate.get()) if custom and self.bitrate.get().strip() else None,
                crf=int(self.crf.get()) if custom and self.crf.get().strip() else None,
                audio_bitrate=int(self.audio_bitrate.get()) if custom else 192)
            opt.validate()
            dest=self.destination(self.convert_dir)
            if not find_engine('ffmpeg') or not find_engine('ffprobe'):
                if messagebox.askyesno('FFmpeg required','The bundled FFmpeg engine is missing. Repair it now? (Repair needs internet.)',parent=self):
                    self.install_engines()
                return
            for file in self.files:self.queue.convert(file,dest,opt)
            self.tabs.set('Activity')
        except (ValueError,OSError) as exc:messagebox.showerror('Convert',str(exc),parent=self)

    def make_activity(self):
        f=self.tabs.tab('Activity')
        f.grid_columnconfigure(0,weight=1);f.grid_rowconfigure(1,weight=1)
        h=ctk.CTkFrame(f,fg_color='transparent')
        h.grid(row=0,column=0,sticky='ew')
        self.heading(h,'Activity','Manage downloads, conversions, and completed files.')
        container=ctk.CTkFrame(f,fg_color='#222830')
        container.grid(row=1,column=0,sticky='nsew',padx=14,pady=5)
        container.grid_rowconfigure(0,weight=1);container.grid_columnconfigure(0,weight=1)
        cols=('name','kind','status','progress','speed','eta','size')
        self.activity=ttk.Treeview(container,columns=cols,show='headings',selectmode='browse')
        for name,label,width in zip(cols,['File','Task','Status','Progress','Speed','ETA','Size'],[260,80,105,85,88,80,92]):
            self.activity.heading(name,text=label); self.activity.column(name,width=width,minwidth=55,stretch=name=='name')
        scroll=ttk.Scrollbar(container,orient='vertical',command=self.activity.yview)
        self.activity.configure(yscrollcommand=scroll.set)
        self.activity.grid(row=0,column=0,sticky='nsew');scroll.grid(row=0,column=1,sticky='ns')
        self.activity.bind('<<TreeviewSelect>>',lambda _:self.activity_detail())
        self.activity.bind('<Double-1>',lambda _:self.open_output())
        bottom=ctk.CTkFrame(f,fg_color='transparent')
        bottom.grid(row=2,column=0,sticky='ew',padx=14,pady=5)
        self.activity_progress=ctk.CTkProgressBar(bottom,progress_color=BLUE)
        self.activity_progress.pack(fill='x',pady=5);self.activity_progress.set(0)
        self.activity_text=ctk.CTkLabel(bottom,text='No jobs yet.',text_color=MUTED,anchor='w',wraplength=760,justify='left')
        self.activity_text.pack(fill='x',pady=3)
        r=ctk.CTkFrame(bottom,fg_color='transparent');r.pack(fill='x',pady=5)
        self.button(r,'Cancel selected',self.cancel_selected,True,126).pack(side='left')
        self.button(r,'Clear history',self.queue.clear,True,110).pack(side='left',padx=6)
        self.button(r,'Open folder',lambda:self.open_output(folder=True),True,100).pack(side='right')
        self.button(r,'Play output',self.play_output,width=110).pack(side='right',padx=6)

    def selected_job(self):
        sel=self.activity.selection()
        if not sel:return None
        return next((j for j in self.queue.snapshots() if j.id==sel[0]),None)

    def refresh_activity(self):
        jobs=self.queue.snapshots()
        ids={j.id for j in jobs}
        for item in self.activity.get_children():
            if item not in ids:self.activity.delete(item)
        for j in jobs:
            vals=(j.name,j.kind,j.status,f'{j.progress*100:.0f}%',j.speed,j.eta,j.size)
            if self.activity.exists(j.id):self.activity.item(j.id,values=vals)
            else:self.activity.insert('','end',iid=j.id,values=vals)
        if not self.activity.selection() and jobs:
            self.activity.selection_set(jobs[-1].id);self.activity.see(jobs[-1].id)
        self.activity_detail()

    def activity_detail(self):
        j=self.selected_job()
        if not j:
            self.activity_progress.set(0);self.activity_text.configure(text='No jobs selected.');return
        self.activity_progress.set(j.progress)
        detail=f'{j.status}  •  {j.detail}'
        if j.output:detail+='  •  '+j.output
        if j.error:detail+='\n'+j.error[-600:]
        self.activity_text.configure(text=detail)

    def cancel_selected(self):
        j=self.selected_job()
        if j:self.queue.cancel(j.id)

    def open_output(self,folder=False):
        j=self.selected_job()
        if not j or not j.output or not Path(j.output).exists():
            messagebox.showinfo('Activity','Select a completed file first.',parent=self);return
        p=Path(j.output);p=p.parent if folder else p
        try:
            if os.name=='nt':os.startfile(str(p))
            elif platform.system()=='Darwin':subprocess.Popen(['open',str(p)])
            else:subprocess.Popen(['xdg-open',str(p)])
        except OSError as exc:messagebox.showerror('Open',str(exc),parent=self)

    def play_output(self):
        j=self.selected_job()
        if j and j.output and Path(j.output).is_file():
            self.tabs.set('Play');self.load_media(Path(j.output))
        else:messagebox.showinfo('Activity','Select a completed file first.',parent=self)

    def poll(self):
        if not self.queue.events.empty():
            import queue
            while True:
                try:self.queue.events.get_nowait()
                except queue.Empty:break
            self.refresh_activity()
        self.after(300,self.poll)

    def make_play(self):
        f=self.tabs.tab('Play')
        f.grid_columnconfigure(0,weight=1);f.grid_rowconfigure(1,weight=1)
        h=ctk.CTkFrame(f,fg_color='transparent');h.grid(row=0,column=0,sticky='ew')
        self.heading(h,'Media player','Open a video or audio file, or browse a folder.')
        main=ctk.CTkFrame(f,fg_color='transparent');main.grid(row=1,column=0,sticky='nsew',padx=14,pady=5)
        main.grid_columnconfigure(1,weight=1);main.grid_rowconfigure(0,weight=1)
        left=ctk.CTkFrame(main,fg_color='#222830',width=225);left.grid(row=0,column=0,sticky='ns',padx=(0,9))
        self.button(left,'Open file',self.choose_media,width=196).pack(fill='x',padx=8,pady=(8,4))
        self.button(left,'Browse folder',self.choose_media_folder,True,196).pack(fill='x',padx=8,pady=(0,5))
        self.play_list=tk.Listbox(left,bg='#222830',fg=WHITE,width=26,relief='flat',highlightthickness=0,selectbackground='#3472bb',font=('Segoe UI',10))
        self.play_list.pack(fill='both',expand=True,padx=7,pady=4)
        self.play_list.bind('<Double-1>',self.play_pick)
        self.play_list.bind('<Return>',self.play_pick)
        right=ctk.CTkFrame(main,fg_color='#13171d',corner_radius=7);right.grid(row=0,column=1,sticky='nsew')
        self.video_surface=tk.Frame(right,bg='#11151b',highlightthickness=0)
        self.video_surface.pack(fill='both',expand=True,padx=3,pady=3)
        self.video_placeholder=tk.Label(self.video_surface,text='Open a media file to play',bg='#11151b',fg=MUTED,font=('Segoe UI',14))
        self.video_placeholder.place(relx=.5,rely=.5,anchor='center')
        self.now_playing=ctk.CTkLabel(right,text='No file selected',text_color=MUTED,anchor='w',wraplength=550)
        self.now_playing.pack(fill='x',padx=9,pady=(0,4))
        controls=ctk.CTkFrame(f,fg_color='transparent');controls.grid(row=2,column=0,sticky='ew',padx=14,pady=(0,8))
        seek=ctk.CTkFrame(controls,fg_color='transparent');seek.pack(fill='x')
        self.play_time=ctk.CTkLabel(seek,text='00:00 / 00:00',width=114,text_color=MUTED);self.play_time.pack(side='right')
        self.position=ctk.CTkSlider(seek,from_=0,to=1000,command=self.seek_media)
        self.position.pack(side='left',fill='x',expand=True,padx=(0,9));self.position.set(0)
        self.position.bind('<ButtonPress-1>',lambda _:setattr(self,'seek_drag',True),add='+')
        self.position.bind('<ButtonRelease-1>',lambda _:setattr(self,'seek_drag',False),add='+')
        r=ctk.CTkFrame(controls,fg_color='transparent');r.pack(fill='x',pady=5)
        self.button(r,'Play',self.play_resume,width=72).pack(side='left')
        self.button(r,'Pause',self.play_pause,True,72).pack(side='left',padx=5)
        self.button(r,'Stop',self.play_stop,True,72).pack(side='left')
        self.button(r,'Fullscreen',self.toggle_fullscreen,True,104).pack(side='right')
        ctk.CTkLabel(r,text='Volume').pack(side='left',padx=(14,5))
        self.player_volume=ctk.CTkSlider(r,from_=0,to=100,number_of_steps=100,command=self.player_set_volume,width=115)
        self.player_volume.pack(side='left');self.player_volume.set(80)

    def choose_media(self):
        name=filedialog.askopenfilename(filetypes=[('Media files',' '.join('*'+ext for ext in sorted(MEDIA_EXTENSIONS))),('All files','*.*')])
        if name:self.load_media(Path(name))

    def choose_media_folder(self):
        name=filedialog.askdirectory()
        if name:
            try:self.play_files=sorted((p for p in Path(name).iterdir() if p.is_file() and p.suffix.lower() in MEDIA_EXTENSIONS),key=lambda p:p.name.lower())
            except OSError as exc:messagebox.showerror('Player',str(exc),parent=self);return
            self.play_list.delete(0,'end')
            for p in self.play_files:self.play_list.insert('end',p.name)

    def play_pick(self,event=None):
        selected=self.play_list.curselection()
        if selected:self.load_media(self.play_files[selected[0]])

    def init_player(self):
        if self.player:return True
        try:
            if os.name=='nt':
                vlc_exe=find_engine('vlc')
                candidates=[Path(vlc_exe).parent] if vlc_exe else []
                candidates.extend([ROOT/'engines'/'vlc',Path(os.environ.get('ProgramFiles','C:/Program Files'))/'VideoLAN/VLC'])
                for directory in candidates:
                    if (directory/'libvlc.dll').is_file():
                        self.dll_dir=os.add_dll_directory(str(directory))
                        os.environ['PYTHON_VLC_LIB_PATH']=str(directory/'libvlc.dll')
                        os.environ['PYTHON_VLC_MODULE_PATH']=str(directory/'plugins')
                        os.environ['VLC_PLUGIN_PATH']=str(directory/'plugins')
                        break
            import vlc
            self.vlc=vlc
            self.instance=vlc.Instance('--no-video-title-show','--quiet')
            if not self.instance:raise RuntimeError('LibVLC instance was not created.')
            self.player=self.instance.media_player_new()
            self.attach_video(self.video_surface)
            self.player.audio_set_volume(int(self.player_volume.get()))
            return True
        except Exception as exc:
            self.player=None
            messagebox.showerror('VLC media player','VLC could not be loaded. Install 64-bit VLC using Install media engines.\n\n'+str(exc),parent=self)
            return False

    def attach_video(self,surface):
        surface.update_idletasks()
        handle=surface.winfo_id()
        if os.name=='nt':self.player.set_hwnd(handle)
        elif platform.system()=='Darwin':self.player.set_nsobject(handle)
        else:self.player.set_xwindow(handle)

    def load_media(self,path):
        if not path.is_file():return
        if not self.init_player():return
        self.player.stop()
        self.current_media=path
        media=self.instance.media_new_path(str(path))
        self.player.set_media(media);media.release()
        self.video_placeholder.place_forget()
        self.now_playing.configure(text=path.name)
        if self.player.play() == -1:messagebox.showerror('Player','VLC could not open this media.',parent=self)

    def play_resume(self):
        if self.player and self.current_media:self.player.play()
        else:self.choose_media()

    def play_pause(self):
        if self.player:self.player.set_pause(1)

    def play_stop(self):
        if self.player:self.player.stop()
        self.position.set(0)

    def player_set_volume(self,value):
        if self.player:self.player.audio_set_volume(int(value))

    def seek_media(self,value):
        if self.player and self.player.is_seekable():self.player.set_position(float(value)/1000)

    def play_tick(self):
        if self.player and self.current_media:
            try:
                duration=self.player.get_length();pos=self.player.get_time()
                if duration>0:
                    self.play_time.configure(text=f'{time_label(pos/1000)} / {time_label(duration/1000)}')
                    if not self.seek_drag:self.position.set(max(0,min(1000,1000*pos/duration)))
                if self.player.get_state()==self.vlc.State.Error:
                    self.now_playing.configure(text='VLC could not play '+self.current_media.name)
            except Exception:pass
        self.after(700,self.play_tick)

    def toggle_fullscreen(self):
        if self.fullscreen:
            self.leave_fullscreen();return
        if not self.player or not self.current_media:return
        self.fullscreen=tk.Toplevel(self)
        self.fullscreen.configure(bg='black');self.fullscreen.attributes('-fullscreen',True)
        self.fullscreen.bind('<Escape>',lambda _:self.leave_fullscreen())
        self.fullscreen.bind('<Double-Button-1>',lambda _:self.leave_fullscreen())
        self.fullscreen.protocol('WM_DELETE_WINDOW',self.leave_fullscreen)
        surface=tk.Frame(self.fullscreen,bg='black');surface.pack(fill='both',expand=True)
        # Reattach while stopped; preserve playback position and pause state.
        self.retarget_video(surface)
        self.fullscreen.focus_force()

    def retarget_video(self,surface):
        pos=self.player.get_time()
        playing=self.player.is_playing()
        self.player.stop();self.attach_video(surface);self.player.play()
        def restore():
            if self.player and pos>=0:
                self.player.set_time(pos)
                if not playing:self.player.set_pause(1)
        self.after(400,restore)

    def leave_fullscreen(self):
        if self.fullscreen:
            self.retarget_video(self.video_surface)
            self.fullscreen.destroy();self.fullscreen=None

    def refresh_engines(self):
        ff=bool(find_engine('ffmpeg') and find_engine('ffprobe'))
        vlc=bool(find_engine('vlc'))
        bundled = ROOT / 'engines' / 'ffmpeg' / 'bin'
        using_bundle = ff and Path(find_engine('ffmpeg')).parent == bundled
        state = 'built-in / ready' if using_bundle else ('ready' if ff else 'missing')
        self.engine_label.configure(text=f'FFmpeg: {state}   |   VLC: {"found" if vlc else "not detected"}')

    def locate_ffmpeg(self):
        path=filedialog.askdirectory(title='Choose a folder containing ffmpeg and ffprobe (usually the bin folder)')
        if not path:return
        try:
            set_ffmpeg_directory(Path(path))
            self.refresh_engines()
            messagebox.showinfo('Media engines','FFmpeg and FFprobe verified. You can convert media now.',parent=self)
        except Exception as exc:
            messagebox.showerror('Media engines',str(exc),parent=self)

    def install_engines(self):
        if os.name!='nt':
            messagebox.showinfo('Media engines','Install FFmpeg and VLC using your operating system’s package manager.',parent=self);return
        script=ROOT/'install-engines.ps1'
        if not script.is_file():
            messagebox.showerror('Media engines','Engine setup script not found. Reinstall CYBER.',parent=self);return
        try:
            self.engine_btn.configure(state='disabled',text='Installing…')
            self.engine_label.configure(text='Checking media engines / optional VLC setup…')
            proc=subprocess.Popen(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(script)],creationflags=subprocess.CREATE_NEW_CONSOLE)
            def check():
                if proc.poll() is None:self.after(1500,check)
                else:
                    self.engine_btn.configure(state='normal',text='Install media engines')
                    self.refresh_engines()
                    if proc.returncode == 0 and find_engine('ffmpeg') and find_engine('ffprobe'):
                        messagebox.showinfo('Media engines','FFmpeg and FFprobe are ready. No restart is needed. Select your media and convert.',parent=self)
                    else:
                        messagebox.showerror('Media engines','Engine installation did not finish. Retry or use Locate FFmpeg. Setup log: '+str(engine_data_dir()/'engine-install.log'),parent=self)
            self.after(1500,check)
        except OSError as exc:
            self.engine_btn.configure(state='normal',text='Install media engines')
            self.refresh_engines()
            messagebox.showerror('Media engines',str(exc),parent=self)

    def close(self):
        if self.queue.active():
            if not messagebox.askyesno('Exit CYBER','Downloads or conversions are active. Cancel them and exit?',parent=self):return
            for j in self.queue.snapshots():
                if j.status not in TERMINAL:self.queue.cancel(j.id)
            self.after(400,self.finish_close)
        else:self.finish_close()

    def finish_close(self):
        if self.queue.active():
            self.after(400,self.finish_close);return
        if self.player:
            try:self.player.stop();self.player.release();self.instance.release()
            except Exception:pass
        self.destroy()


if __name__=='__main__':
    Cyber().mainloop()
