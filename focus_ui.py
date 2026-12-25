"""Native NEWTON focus UI. No network, no power-setting changes, no microphone."""
import math, os, sys, time, threading
from pathlib import Path
from collections import OrderedDict
import tkinter as tk
from tkinter import messagebox
from tkinter import font as tkfont
from focus_core import Focus, read_state, atomic_store, clock_text, ASSETS
from voice_service import make_chirp, choose_sound

BG="#000000"; PANEL="#181818"; FG="#ffffff"; MUTED="#aaaaaa"
def button(parent,text,command,white=False):
    return tk.Button(parent,text=text,command=command,bg="#ededed" if white else "#303030",
        fg="#111111" if white else FG,activebackground="#bbbbbb" if white else "#484848",
        activeforeground="#111111" if white else FG,bd=0,padx=10,pady=7,font=("Segoe UI",10))

class FocusUI:
    def __init__(self,app,render_eye):
        self.app=app;self.root=app.root;self.canvas=app.canvas;self.render_eye=render_eye
        self.model=Focus(read_state());self.previous_full=False;self.window=None;self.guide=None
        self.last_phrase_at=0;self.laughed=False;self.last_save=0;self.reveal_until=0
        self.cache=OrderedDict();self.fonts=OrderedDict();self.refs=[];self.active=False;self.audio_thread=None
        self.dock=tk.Canvas(self.root,width=366,height=64,bg=BG,highlightthickness=0,bd=0)
        self.dock.create_rectangle(18,1,348,63,fill="#191919",outline="");self.dock.create_rectangle(1,18,365,46,fill="#191919",outline="")
        for x,y in ((1,1),(331,1),(1,29),(331,29)):self.dock.create_oval(x,y,x+34,y+34,fill="#191919",outline="")
        self.dock.create_line(18,1,348,1,fill="#444444");self.dock.create_line(18,63,348,63,fill="#313131")
        self.dock_buttons={};self.dock_images=[]
        actions=[("mic","Microphone",app.toggle_mic),("full","Fullscreen",app.toggle_full),("auto","Automatic display",app.cycle_ambient),("mood","Expression",app.demo),("tasks","Daily tasks",self.tasks_window),("focus","Focus mode",self.request),("settings","Settings",app.open_settings)]
        x=10
        for i,(name,label,fn) in enumerate(actions):
            if i in (4,6):
                self.dock.create_line(x+2,12,x+2,50,fill="#555555");x+=7
            photo=tk.PhotoImage(file=str(ASSETS/f"dock-{name}.png"),master=self.root);self.dock_images.append(photo)
            b=tk.Button(self.dock,image=photo,bg="#191919",activebackground="#191919",bd=0,highlightthickness=0,padx=0,pady=0,command=fn,takefocus=True)
            b.bind("<Enter>",lambda e,b=b,x=x,label=label:self.hover(b,x,label))
            b.bind("<Leave>",lambda e,b=b,x=x:self.unhover(b,x));b.bind("<FocusIn>",lambda e,label=label:self.app.reply.set(label))
            b.place(x=x,y=8,width=42,height=42);self.dock_buttons[name]=b;x+=48
        self.dock_tip=tk.Label(self.root,bg="#202020",fg=FG,font=("Segoe UI",9),padx=8,pady=3)
        self.dock.place(relx=.5,rely=1,y=-25,anchor="s")
        self.root.bind("<Motion>",self.motion,add="+")
        self.root.bind("<Tab>",self.motion,add="+")
    def hover(self,b,x,label):
        b.place_configure(y=4);self.dock_tip.configure(text=label);self.dock_tip.place(relx=.5,rely=1,y=-94,anchor="s");self.reveal_until=time.monotonic()+3
    def unhover(self,b,x):
        b.place_configure(y=8);self.dock_tip.place_forget()
    def motion(self,event):
        try:
            if self.root.winfo_height()-(event.y_root-self.root.winfo_rooty())<100 or getattr(event,"keysym","")=="Tab":
                self.reveal_until=time.monotonic()+3
        except tk.TclError:pass
    def update_dock(self,now):
        self.dock_buttons["mic"].configure(state="disabled" if self.active or str(self.app.mic_button.cget("state"))=="disabled" else "normal")
        visible=(not self.active and not self.app.full) or (now<self.reveal_until and self.app.ambient_tick is None)
        if visible:self.dock.place(relx=.5,rely=1,y=-25,anchor="s");self.dock.tk.call("raise",str(self.dock))
        else:self.dock.place_forget();self.dock_tip.place_forget()
    def save(self,now=None):
        try:atomic_store(self.model.state(time.monotonic() if now is None else now))
        except OSError:self.app.reply.set("Could not save focus tasks. They remain in memory.")
    def tasks_window(self):
        if self.window is not None:self.window.lift();return
        win=tk.Toplevel(self.root);self.window=win;win.title("NEWTON — Today's tasks");win.configure(bg=PANEL);win.geometry("430x490");win.minsize(370,360);win.transient(self.root)
        def close():
            self.window=None
            if win.winfo_exists():win.destroy()
        win.protocol("WM_DELETE_WINDOW",close);win.bind("<Escape>",lambda _: (close(),"break")[-1])
        frame=tk.Frame(win,bg=PANEL,padx=20,pady=18);frame.pack(fill="both",expand=True)
        tk.Label(frame,text="Today's Tasks",fg=FG,bg=PANEL,font=("Segoe UI",18,"bold")).pack(anchor="w")
        self.progress_label=tk.Label(frame,bg=PANEL,fg=MUTED,font=("Segoe UI",10));self.progress_label.pack(anchor="w",pady=(4,13))
        add=tk.Frame(frame,bg=PANEL);add.pack(fill="x")
        task=tk.Entry(add,bg="#282828",fg=FG,insertbackground=FG,bd=0,font=("Segoe UI",11));task.pack(side="left",fill="x",expand=True,ipady=8,padx=(0,6))
        mins=tk.Entry(add,width=5,bg="#282828",fg=FG,insertbackground=FG,bd=0,font=("Segoe UI",10));mins.insert(0,"25");mins.pack(side="left",ipady=8)
        tk.Label(add,text="min",bg=PANEL,fg=MUTED).pack(side="left",padx=5)
        def add_task(*_):
            try:self.model.add(task.get(),mins.get())
            except (ValueError,OverflowError):messagebox.showinfo("NEWTON","Enter a task and 0.1–720 minutes.",parent=win);return
            task.delete(0,"end");self.save();self.render_tasks();task.focus_set()
        button(add,"+",add_task,True).pack(side="right");task.bind("<Return>",add_task)
        self.list_canvas=tk.Canvas(frame,bg=PANEL,bd=0,highlightthickness=0)
        scroll=tk.Scrollbar(frame,orient="vertical",command=self.list_canvas.yview)
        self.list_frame=tk.Frame(self.list_canvas,bg=PANEL);wid=self.list_canvas.create_window(0,0,window=self.list_frame,anchor="nw")
        self.list_frame.bind("<Configure>",lambda e:self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all")))
        self.list_canvas.bind("<Configure>",lambda e:self.list_canvas.itemconfigure(wid,width=e.width))
        self.list_canvas.configure(yscrollcommand=scroll.set)
        buttons=tk.Frame(frame,bg=PANEL);buttons.pack(side="bottom",fill="x",pady=(10,0))
        self.start_button=button(buttons,"Start Focus",lambda:(close(),self.request()),True);self.start_button.pack(fill="x")
        tk.Label(buttons,text="Time up advances automatically. Check finished tasks.",bg=PANEL,fg=MUTED,wraplength=340,font=("Segoe UI",9)).pack(pady=8)
        scroll.pack(side="right",fill="y",pady=10);self.list_canvas.pack(fill="both",expand=True,pady=10)
        self.render_tasks();task.focus_set()
    def render_tasks(self):
        if self.window is None:return
        self.progress_label.configure(text=f"{sum(t.done for t in self.model.tasks)} of {len(self.model.tasks)} completed")
        self.start_button.configure(text="End Focus" if self.active else "Start Focus",state="normal" if self.active or self.model.next_task() else "disabled")
        for w in self.list_frame.winfo_children():w.destroy()
        for task in self.model.tasks:
            row=tk.Frame(self.list_frame,bg=PANEL);row.pack(fill="x",pady=5)
            v=tk.BooleanVar(value=task.done)
            def checked(t=task,v=v):
                was_work=self.model.phase=="work";self.model.check(t,v.get(),time.monotonic());self.save();self.render_tasks()
                if was_work and self.model.phase=="celebration":self.laughed=False
            tk.Checkbutton(row,variable=v,command=checked,bg=PANEL,fg=FG,selectcolor="#333333",activebackground=PANEL,bd=0).pack(side="left")
            details=tk.Frame(row,bg=PANEL);details.pack(side="left",fill="x",expand=True)
            tk.Label(details,text=task.text,bg=PANEL,fg=MUTED if task.done else FG,wraplength=210,justify="left",font=("Segoe UI",10)).pack(anchor="w")
            text="IN FOCUS" if task is self.model.current else "TIME UP" if task.elapsed and not task.done else f"{task.seconds/60:g} min"
            tk.Label(details,text=text,bg=PANEL,fg=MUTED,font=("Segoe UI",9)).pack(anchor="w")
            def delete(t=task):
                if t is self.model.current:return
                self.model.tasks=[x for x in self.model.tasks if x is not t];self.save();self.render_tasks()
            button(row,"×",delete).pack(side="right")
            if task.elapsed and not task.done:
                def reset(t=task):self.model.reset(t);self.save();self.render_tasks()
                button(row,"↻",reset).pack(side="right",padx=3)
    def request(self):
        if self.active:self.pause();return
        if not self.model.next_task():self.tasks_window();return
        if self.guide is not None:self.guide.lift();return
        win=tk.Toplevel(self.root);self.guide=win;win.title("Before you focus");win.geometry("460x390");win.configure(bg=PANEL);win.transient(self.root)
        f=tk.Frame(win,bg=PANEL,padx=24,pady=20);f.pack(fill="both",expand=True)
        tk.Label(f,text="Before you focus",bg=PANEL,fg=FG,font=("Segoe UI",20,"bold")).pack(anchor="w")
        guide="Optional: keep your screen awake while plugged in.\n\nSettings → System → Power & battery\nScreen, sleep & hibernate timeouts\n\nSet both screen-off and sleep timeouts to Never if desired. Restore previous settings afterward. NEWTON does not change these settings."
        tk.Label(f,text=guide,bg=PANEL,fg="#cccccc",justify="left",wraplength=405,font=("Segoe UI",11)).pack(anchor="w",pady=12)
        def close():self.guide=None;win.destroy()
        def open_power():
            try:
                if sys.platform!="win32":raise OSError()
                os.startfile("ms-settings:powersleep")
            except OSError:messagebox.showinfo("NEWTON","Open Settings manually using the steps shown.",parent=win)
        button(f,"Open Windows settings",open_power).pack(fill="x")
        ready=tk.BooleanVar(value=False)
        def go():close();self.start()
        b=button(f,"Continue to Focus",go,True);b.configure(state="disabled")
        tk.Checkbutton(f,text="I reviewed the optional settings",variable=ready,command=lambda:b.configure(state="normal" if ready.get() else "disabled"),bg=PANEL,fg=FG,selectcolor="#333333",activebackground=PANEL).pack(anchor="w",pady=10)
        b.pack(fill="x");win.protocol("WM_DELETE_WINDOW",close);win.bind("<Escape>",lambda _:(close(),"break")[-1])
    def start(self):
        if self.active or not self.app.desktop_available:return
        if not self.model.start(time.monotonic()):return
        self.previous_full=self.app.full
        if self.app.ambient_tick is not None:self.app.leave_ambient();self.previous_full=False
        self.app.voice.stop();self.app.voice_held=False;self.root.deiconify()
        self.active=True;self.last_phrase_at=time.monotonic();self.laughed=False;self.reveal_until=0
        self.app.set_full(True);self.canvas.delete("face");self.save();self.render_tasks()
    def pause(self,restore=True):
        if not self.active:return
        self.model.pause(time.monotonic());self.active=False;self.canvas.delete("focus");self.refs=[];self.save()
        if restore:self.app.set_full(self.previous_full)
        self.app.change("idle");self.app.wake();self.render_tasks()
    def shutdown(self):
        self.pause(False);self.save()
    def laugh(self):
        if not self.model.sound or sys.platform!="win32" or (self.audio_thread and self.audio_thread.is_alive()):return
        def run():
            try:
                import winsound
                winsound.PlaySound(make_chirp(choose_sound("laugh")),winsound.SND_MEMORY|winsound.SND_NODEFAULT)
            except (RuntimeError,OSError):pass
        self.audio_thread=threading.Thread(target=run,daemon=True,name="newton-focus-laugh");self.audio_thread.start()
    def tick(self,now):
        self.update_dock(now)
        if not self.active:return False
        # Do not continue hidden or on a locked/noninteractive desktop.
        if not self.app.desktop_available or self.root.state() in ("iconic","withdrawn"):
            self.pause();return False
        m=self.model
        if m.phase=="work":
            if m.remaining(now)<=0:
                m.finish(now);self.save();self.render_tasks();self.laughed=False
            elif now-self.last_phrase_at>=11.1:
                m.phrase=m.next_phrase();self.last_phrase_at=now;self.save()
        if m.phase=="celebration":
            elapsed=now-m.celebration_started
            if elapsed>=1.65 and not self.laughed:self.laughed=True;self.laugh()
            if elapsed>=7.7:
                if m.start(now):self.last_phrase_at=now;self.save();self.render_tasks()
                else:self.pause();self.app.reply.set("All focus sessions finished. Review your tasks.");return False
        self.draw(now);return True
    def photo(self,key,build):
        item=self.cache.get(key)
        if item is None:
            item=tk.PhotoImage(data=build().ppm(),format="PPM",master=self.root);self.cache[key]=item
            if len(self.cache)>40:self.cache.popitem(last=False)
        else:self.cache.move_to_end(key)
        self.refs.append(item);return item
    def text(self,text,x,y,width,size,opacity,spacing=.10):
        if opacity<=.01:return
        size=max(12,min(126,int(size)));width=max(100,min(1400,int(width)));text=text.upper()
        # Font is registered privately before Tk starts. Tk handles glyph antialiasing.
        def getfont(sz):
            if sz not in self.fonts:
                font=tkfont.Font(root=self.root,family="Cormorant Garamond",size=-sz)
                self.fonts[sz]=(font,{c:font.measure(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 :"})
                if len(self.fonts)>32:self.fonts.popitem(last=False)
            else:self.fonts.move_to_end(sz)
            return self.fonts[sz]
        font,measure=getfont(size)
        gap=size*spacing
        def length(line):return sum(measure.get(c,size*.5) for c in line)+max(0,len(line)-1)*gap
        if " " not in text:
            while length(text)>width and size>12:
                size-=1;font,measure=getfont(size);gap=size*spacing
        lines=[];line=""
        for word in text.split():
            candidate=(line+" "+word).strip()
            if line and length(candidate)>width:lines.append(line);line=word
            else:line=candidate
        if line:lines.append(line)
        v=round(255*max(0,min(1,opacity)));color=f"#{v:02x}{v:02x}{v:02x}"
        line_height=font.metrics("linespace")*1.2
        for index,line in enumerate(lines):
            xx=x-length(line)/2;yy=y+(index-(len(lines)-1)/2)*line_height
            for char in line:
                cw=measure.get(char,size*.5)
                self.canvas.create_text(xx+cw/2,yy,text=char,font=font,fill=color,tags="focus")
                xx+=cw+gap
    def draw(self,now):
        c=self.canvas;c.delete("face");c.delete("focus");self.refs=[]
        w,h=max(1,c.winfo_width()),max(1,c.winfo_height());m=self.model
        if m.phase=="work":
            elapsed=now-self.last_phrase_at
            alpha=max(0,min(1,elapsed/1.45,(11.1-elapsed)/1.45))
            self.text(m.phrase,w/2,h/2,w*.88,w*(.08 if " " not in m.phrase else .041),alpha)
            self.text(clock_text(m.remaining(now)),w/2,h-(107 if now<self.reveal_until else 24),180,16,1,.12)
        else:
            elapsed=now-m.celebration_started
            # Last phrase fades before eyes arrive, eyes remain through announcement.
            if elapsed<.85:self.text(m.phrase,w/2,h/2,w*.88,w*(.08 if " " not in m.phrase else .041),1-elapsed/.85)
            alpha=max(0,min(1,(elapsed-.65)/.8,(7.7-elapsed)/.9 if m.next_task() else 1))
            size=max(26,min(100,w*.052))*self.app.settings["eye_size"]/100
            joy=1
            if 1.65<=elapsed<2.85:
                t=(elapsed-1.65)/1.2;joy=1-.56*math.sin(math.pi*t)*(.78+.22*math.cos(t*math.pi*4))
            if alpha>.02:
                shade=round(alpha*16)/16;ww=max(1,round(size));hh=max(2,round(size*2*joy));glow=self.app.settings["glow"]
                def build():
                    return self.render_eye(ww,hh,glow,round(shade*16))
                eye=self.photo(("eye",ww,hh,glow,shade),build)
                for dx in (-1,1):c.create_image(w/2+dx*size*2.42/2,h/2,image=eye,tags="focus")
            if elapsed>=2.9:
                msg="Now on to your next task" if m.next_task() else "All focus sessions finished"
                opacity=max(0,min(1,(elapsed-2.9)/.9,(7.7-elapsed)/.9))
                self.text(msg,w/2,min(h-25,h/2+size+41),w*.9,min(40,w*.028),opacity)
