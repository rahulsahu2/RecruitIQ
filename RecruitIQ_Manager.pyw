import os, sys, subprocess, threading, time, urllib.request, urllib.error, socket, tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path

BASE = Path(__file__).resolve().parent
PYTHON = BASE / '.venv' / 'Scripts' / 'python.exe'
REQ = BASE / 'requirements.txt'
LOG = BASE / 'data' / 'server.log'
PORT = 8766

class Manager(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('RecruitIQ Manager')
        self.geometry('760x500')
        self.minsize(680, 430)
        self.proc = None
        self.create_ui()
        self.protocol('WM_DELETE_WINDOW', self.on_close)
        self.after(500, self.refresh_status)

    def create_ui(self):
        root = ttk.Frame(self, padding=18); root.pack(fill='both', expand=True)
        ttk.Label(root, text='RecruitIQ', font=('Segoe UI', 22, 'bold')).pack(anchor='w')
        ttk.Label(root, text='Recruitment Operations • Local / LAN Server', font=('Segoe UI', 10)).pack(anchor='w', pady=(0,12))
        status = ttk.Frame(root); status.pack(fill='x', pady=(0,10))
        self.status = ttk.Label(status, text='Checking server...', font=('Segoe UI', 11, 'bold'))
        self.status.pack(side='left')
        self.url = ttk.Label(status, text='http://localhost:8766/', cursor='hand2')
        self.url.pack(side='right')
        self.url.bind('<Button-1>', lambda e:self.open_browser())

        btns=ttk.Frame(root); btns.pack(fill='x', pady=8)
        self.start_btn=ttk.Button(btns,text='Start RecruitIQ',command=self.start_server); self.start_btn.pack(side='left',padx=(0,8))
        self.stop_btn=ttk.Button(btns,text='Stop Server',command=self.stop_server); self.stop_btn.pack(side='left',padx=8)
        ttk.Button(btns,text='Open in Browser',command=self.open_browser).pack(side='left',padx=8)
        ttk.Button(btns,text='Reset Admin Password',command=self.reset_admin).pack(side='left',padx=8)
        ttk.Button(btns,text='Open Log',command=self.open_log).pack(side='left',padx=8)

        info=ttk.LabelFrame(root,text='Access',padding=12); info.pack(fill='x',pady=10)
        ttk.Label(info,text='Local:  http://localhost:8766/').pack(anchor='w')
        ttk.Label(info,text='LAN:    http://<SERVER-IP>:8766/').pack(anchor='w')
        ttk.Label(info,text='Initial / reset login: admin / admin  •  Change password later from My Profile.').pack(anchor='w')

        logf=ttk.LabelFrame(root,text='Server Log',padding=8); logf.pack(fill='both',expand=True,pady=(5,0))
        
        loginner=ttk.Frame(logf); loginner.pack(fill='both',expand=True)
        self.logbox=tk.Text(loginner,height=12,wrap='none',font=('Consolas',9),yscrollcommand=lambda *args:self.logscroll.set(*args),xscrollcommand=lambda *args:self.logxscroll.set(*args))
        self.logscroll=ttk.Scrollbar(loginner,orient='vertical',command=self.logbox.yview)
        self.logxscroll=ttk.Scrollbar(loginner,orient='horizontal',command=self.logbox.xview)
        self.logbox.grid(row=0,column=0,sticky='nsew'); self.logscroll.grid(row=0,column=1,sticky='ns'); self.logxscroll.grid(row=1,column=0,sticky='ew')
        loginner.rowconfigure(0,weight=1); loginner.columnconfigure(0,weight=1)
        self.after(1000,self.tail_log)

    def ensure_env(self):
        if not PYTHON.exists():
            messagebox.showinfo('RecruitIQ','Creating Python virtual environment. This may take a moment.')
            r=subprocess.run([sys.executable,'-m','venv',str(BASE/'.venv')],cwd=BASE)
            if r.returncode: raise RuntimeError('Could not create .venv')
        if not (BASE/'.venv'/'Scripts'/'uvicorn.exe').exists():
            self.status.config(text='Installing required packages...')
            r=subprocess.run([str(PYTHON),'-m','pip','install','-r',str(REQ)],cwd=BASE,capture_output=True,text=True)
            if r.returncode: raise RuntimeError((r.stderr or r.stdout)[-3000:])

    def start_server(self):
        if self.is_up():
            self.open_browser(); return
        try:
            self.ensure_env()
            LOG.parent.mkdir(parents=True,exist_ok=True)
            logfh=open(LOG,'a',encoding='utf-8',errors='replace')
            env=os.environ.copy(); env['PYTHONPATH']=str(BASE); env['PYTHONUNBUFFERED']='1'
            self.proc=subprocess.Popen([str(PYTHON),str(BASE/'run_server.py')],cwd=BASE,env=env,stdout=logfh,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            self.status.config(text='Starting RecruitIQ...')
            threading.Thread(target=self.wait_ready,daemon=True).start()
        except Exception as e:
            messagebox.showerror('Startup Error',str(e)); self.status.config(text='Startup failed')

    def wait_ready(self):
        for _ in range(40):
            if self.is_up():
                self.after(0,lambda:self.status.config(text='● RecruitIQ is running'))
                self.after(0,self.open_browser)
                return
            time.sleep(.5)
        self.after(0,lambda:self.status.config(text='Server did not start — check log'))
        self.after(0,lambda:messagebox.showerror('RecruitIQ','Server did not start within 20 seconds. Check the Server Log below.'))

    def is_up(self):
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{PORT}/health',timeout=1) as r:
                return r.status==200
        except Exception:return False

    def open_browser(self):
        import webbrowser; webbrowser.open(f'http://localhost:{PORT}/')


    def force_stop_port(self):
        try:
            import subprocess
            r=subprocess.run(['cmd','/c',f'netstat -ano | findstr :{PORT}'],cwd=BASE,capture_output=True,text=True)
            pids=set()
            for line in r.stdout.splitlines():
                parts=line.split()
                if parts and parts[-1].isdigit() and parts[-1] != '0': pids.add(parts[-1])
            if not pids:
                messagebox.showinfo('RecruitIQ','No process is listening on port 8766.')
                return
            if not messagebox.askyesno('Force Stop', 'Stop process(es) using RecruitIQ port 8766?\n\nPIDs: '+', '.join(sorted(pids))): return
            for pid in pids:
                subprocess.run(['taskkill','/PID',pid,'/F'],cwd=BASE,capture_output=True,text=True)
            self.status.config(text='● Server stopped')
            messagebox.showinfo('RecruitIQ','Port 8766 has been released. You can now start RecruitIQ again.')
        except Exception as e:
            messagebox.showerror('Force Stop Failed',str(e))
    def stop_server(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:self.proc.wait(timeout=5)
            except: self.proc.kill()
            self.status.config(text='● Server stopped')
        else:
            self.status.config(text='Server stopped')

    def reset_admin(self):
        if not messagebox.askyesno('Reset Administrator','Reset the local administrator password to admin?\n\nYou will be asked to change it after login.'):
            return
        try:
            self.ensure_env()
            r=subprocess.run([str(PYTHON),str(BASE/'reset_admin.py')],cwd=BASE,capture_output=True,text=True)
            if r.returncode==0:
                messagebox.showinfo('Administrator Reset','Username: admin\nPassword: admin\n\nFirst login will require a new password.')
            else: messagebox.showerror('Reset Failed',r.stderr or r.stdout)
        except Exception as e: messagebox.showerror('Reset Failed',str(e))

    def open_log(self):
        if LOG.exists(): os.startfile(LOG)
        else: messagebox.showinfo('Server Log','No server log has been created yet.')

    def tail_log(self):
        try:
            if LOG.exists():
                text=LOG.read_text(encoding='utf-8',errors='replace')[-12000:]
                self.logbox.delete('1.0','end'); self.logbox.insert('1.0',text); self.logbox.see('end')
        except Exception: pass
        self.after(1000,self.tail_log)

    def refresh_status(self):
        self.status.config(text='● RecruitIQ is running' if self.is_up() else '● Server stopped')
        self.after(2000,self.refresh_status)

    def on_close(self):
        if self.proc and self.proc.poll() is None:
            if messagebox.askyesno('Exit RecruitIQ Manager','Stop the RecruitIQ server and exit?'):
                self.stop_server(); self.destroy()
        else:self.destroy()

if __name__=='__main__':
    Manager().mainloop()
