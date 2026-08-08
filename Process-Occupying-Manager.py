import psutil
import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import queue

# 尝试导入拖放支持
try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    HAS_DND = True
except ImportError:
    HAS_DND = False
    print("提示：安装 tkinterdnd2 可启用拖放功能 (pip install tkinterdnd2)")


class FileLockerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("文件占用管理器")
        self.root.geometry("650x480")
        
        # 状态变量
        self.is_scanning = False
        self.scan_queue = queue.Queue()
        
        self.create_widgets()
        self._set_buttons_state(True)
        
        # 如果支持拖放，注册拖放目标
        if HAS_DND:
            self._setup_drag_drop()
    
    def _setup_drag_drop(self):
        """设置拖放支持"""
        # 将整个窗口注册为拖放目标
        self.root.drop_target_register(DND_FILES)
        self.root.dnd_bind('<<Drop>>', self.on_drop)
        # 同时让文件路径输入框接受拖放
        self.entry_path.drop_target_register(DND_FILES)
        self.entry_path.dnd_bind('<<Drop>>', self.on_drop)
        # 在状态栏显示提示
        self.status_var.set("就绪 — 可将文件拖入窗口自动扫描")
    
    def on_drop(self, event):
        """处理文件拖放事件"""
        # 获取拖放的文件路径（可能包含花括号或换行）
        files = event.data
        # 去除可能的花括号和换行，并分割多个文件
        if files.startswith('{') and files.endswith('}'):
            files = files[1:-1]
        # 多个文件用空格分隔（在Windows上），但可能包含空格路径，用更健壮的方式处理
        # 实际tkinterdnd2会以' '分隔，但路径中可能包含空格，更可靠的是用换行或特定格式
        # 我们简单取第一个，如果包含多个，用splitlines或split
        # 注意：拖放多个文件时，event.data可能以空格分隔，但路径可能含空格，用换行符分割较安全
        # 实际测试，Windows上以'\r\n'分隔，但也不一定。我们使用列表解析
        # 使用splitlines处理
        file_list = files.splitlines()
        # 如果还是包含空格，尝试按空格分割（如果文件路径不包含空格）
        if len(file_list) == 1 and ' ' in file_list[0] and not os.path.exists(file_list[0]):
            # 可能是空格分隔的多文件
            file_list = file_list[0].split()
        # 过滤空字符串
        file_list = [f.strip() for f in file_list if f.strip()]
        if not file_list:
            return
        # 取第一个文件
        first_file = file_list[0]
        # 去除可能存在的引号
        first_file = first_file.strip('"').strip("'")
        if os.path.exists(first_file):
            self.file_path.set(first_file)
            self.scan_processes()
        else:
            messagebox.showwarning("无效文件", f"无法识别文件路径：\n{first_file}")
    
    def create_widgets(self):
        # 文件选择区域
        frame_file = ttk.LabelFrame(self.root, text="选择文件", padding=10)
        frame_file.pack(fill="x", padx=10, pady=5)
        
        self.file_path = tk.StringVar()
        self.file_path.trace('w', lambda *args: self.clear_list())
        self.entry_path = ttk.Entry(frame_file, textvariable=self.file_path, width=50)
        self.entry_path.pack(side="left", padx=5)
        
        btn_browse = ttk.Button(frame_file, text="浏览...", command=self.browse_file)
        btn_browse.pack(side="left")
        
        # 进程列表区域
        frame_process = ttk.LabelFrame(self.root, text="占用进程列表", padding=10)
        frame_process.pack(fill="both", expand=True, padx=10, pady=5)
        
        tree_frame = ttk.Frame(frame_process)
        tree_frame.pack(fill="both", expand=True)
        
        self.tree = ttk.Treeview(tree_frame, columns=("pid", "name"), show="headings", height=12)
        self.tree.heading("pid", text="PID")
        self.tree.heading("name", text="进程名称")
        self.tree.column("pid", width=80, anchor="center")
        self.tree.column("name", width=250)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 操作按钮区域
        frame_actions = ttk.Frame(self.root)
        frame_actions.pack(fill="x", padx=10, pady=5)
        
        row1 = ttk.Frame(frame_actions)
        row1.pack(fill="x", pady=2)
        self.btn_scan = ttk.Button(row1, text="扫描占用", command=self.scan_processes)
        self.btn_scan.pack(side="left", padx=5)
        self.btn_clear = ttk.Button(row1, text="清空列表", command=self.clear_list)
        self.btn_clear.pack(side="left", padx=5)
        ttk.Separator(row1, orient="vertical").pack(side="left", fill="y", padx=10)
        
        row2 = ttk.Frame(frame_actions)
        row2.pack(fill="x", pady=2)
        self.btn_kill = ttk.Button(row2, text="结束进程 (优雅)", command=self.kill_processes)
        self.btn_kill.pack(side="left", padx=5)
        self.btn_force = ttk.Button(row2, text="强制结束进程", command=self.force_kill_processes)
        self.btn_force.pack(side="left", padx=5)
        
        # 状态栏
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x", padx=10, pady=(5, 10))
    
    def _set_buttons_state(self, enabled):
        state = "normal" if enabled else "disabled"
        self.btn_scan.config(state=state)
        self.btn_kill.config(state=state)
        self.btn_force.config(state=state)
        self.btn_clear.config(state=state)
    
    def browse_file(self):
        file = filedialog.askopenfilename()
        if file:
            self.file_path.set(file)
            self.scan_processes()
    
    def scan_processes(self):
        if self.is_scanning:
            return
        
        file_path = self.file_path.get().strip()
        if not file_path:
            messagebox.showwarning("警告", "请先选择文件！")
            return
        
        try:
            abs_path = os.path.realpath(os.path.normpath(file_path))
        except Exception:
            abs_path = file_path
        
        if not os.path.exists(abs_path):
            messagebox.showerror("错误", f"文件不存在：\n{abs_path}")
            return
        
        self.clear_list()
        self.status_var.set("正在扫描进程（后台线程），请稍候...")
        self._set_buttons_state(False)
        self.is_scanning = True
        
        thread = threading.Thread(target=self._scan_thread, args=(abs_path,), daemon=True)
        thread.start()
        self._check_scan_complete()
    
    def _scan_thread(self, target_path):
        results = []
        found_pids = set()
        try:
            procs = psutil.process_iter(attrs=['pid', 'name', 'open_files'])
            for proc in procs:
                try:
                    open_files = proc.info.get('open_files')
                    if not open_files:
                        continue
                    for file_obj in open_files:
                        # 使用 os.path.samefile 比较文件是否相同（处理硬链接、符号链接、大小写）
                        try:
                            if os.path.samefile(file_obj.path, target_path):
                                pid = proc.info['pid']
                                if pid not in found_pids:
                                    found_pids.add(pid)
                                    results.append((pid, proc.info['name']))
                                break
                        except (OSError, ValueError):
                            # 如果路径无效，跳过
                            continue
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue
                except Exception:
                    continue
        except Exception as e:
            self.scan_queue.put(('error', str(e)))
            return
        
        self.scan_queue.put(('result', results))
    
    def _check_scan_complete(self):
        try:
            item = self.scan_queue.get_nowait()
            if item[0] == 'result':
                results = item[1]
                for pid, name in results:
                    self.tree.insert("", "end", values=(pid, name))
                if results:
                    self.status_var.set(f"扫描完成，共找到 {len(results)} 个进程")
                    first = self.tree.get_children()
                    if first:
                        self.tree.selection_set(first[0])
                        self.tree.focus(first[0])
                else:
                    self.status_var.set("未找到占用进程")
                    # 给出可能原因
                    messagebox.showinfo("提示", 
                        "未扫描到任何进程占用该文件。\n"
                        "可能原因：\n"
                        "1. 文件确实未被任何程序打开。\n"
                        "2. 文件被系统进程（如杀毒软件）占用，需要管理员权限才能查看。\n"
                        "3. 文件路径存在符号链接，请尝试使用物理路径。")
                self.is_scanning = False
                self._set_buttons_state(True)
            elif item[0] == 'error':
                messagebox.showerror("扫描错误", f"扫描过程中发生异常：\n{item[1]}")
                self.status_var.set("扫描出错")
                self.is_scanning = False
                self._set_buttons_state(True)
        except queue.Empty:
            if self.is_scanning:
                self.root.after(100, self._check_scan_complete)
            return
        except Exception as e:
            self.status_var.set(f"检查线程异常：{e}")
            self.is_scanning = False
            self._set_buttons_state(True)
    
    def kill_processes(self):
        self._kill_selected(force=False)
    
    def force_kill_processes(self):
        self._kill_selected(force=True)
    
    def _kill_selected(self, force):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择要结束的进程！")
            return
        
        action = "强制终止" if force else "终止"
        if not messagebox.askyesno("确认", f"确定要{action}选中的 {len(selected)} 个进程吗？\n该操作不可撤销！"):
            return
        
        success_count = 0
        for item in selected:
            pid = int(self.tree.item(item, "values")[0])
            try:
                proc = psutil.Process(pid)
                if force:
                    proc.kill()
                    self.tree.delete(item)
                    success_count += 1
                else:
                    proc.terminate()
                    gone, alive = psutil.wait_procs([proc], timeout=3)
                    if alive:
                        for p in alive:
                            p.kill()
                    self.tree.delete(item)
                    success_count += 1
            except psutil.NoSuchProcess:
                self.tree.delete(item)
                success_count += 1
            except Exception as e:
                messagebox.showerror("错误", f"{action}进程 PID={pid} 失败：\n{e}")
        
        self.status_var.set(f"成功{action} {success_count} 个进程")
    
    def clear_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.status_var.set("列表已清空")


if __name__ == "__main__":
    if HAS_DND:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()
    app = FileLockerApp(root)
    root.mainloop()
