import psutil
import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import queue
import sys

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
        
        # 语言配置
        self.lang = 'zh'  # 'zh' 或 'en'
        self.lang_index = 0  # 0: 中文, 1: 英文
        self.texts = {
            # 窗口标题
            'window_title': ('文件占用管理器', 'File Locker Manager'),
            
            # 文件选择区域
            'lbl_file_frame': ('选择文件', 'Select File'),
            'btn_browse': ('浏览...', 'Browse...'),
            
            # 进程列表区域
            'lbl_process_frame': ('占用进程列表', 'Process List'),
            'col_pid': ('PID', 'PID'),
            'col_name': ('进程名称', 'Process Name'),
            
            # 按钮
            'btn_scan': ('扫描占用', 'Scan'),
            'btn_clear': ('清空列表', 'Clear'),
            'btn_kill': ('结束进程 (优雅)', 'Terminate (Graceful)'),
            'btn_force': ('强制结束进程', 'Force Kill'),
            'btn_lang': ('切换到英文', 'Switch to Chinese'),
            
            # 状态栏初始文本
            'status_ready': ('就绪', 'Ready'),
            'status_drag_hint': ('就绪 — 可将文件拖入窗口自动扫描', 'Ready — Drag file here to scan'),
            'status_scanning': ('正在扫描进程（后台线程），请稍候...', 'Scanning processes (background), please wait...'),
            'status_scan_complete': ('扫描完成，共找到 {} 个进程', 'Scan complete, found {} processes'),
            'status_scan_complete_detail': ('扫描完成，共找到 {} 个进程（共扫描 {} 个进程）', 'Scan complete, found {} processes (scanned {})'),
            'status_no_process': ('未找到占用进程', 'No process found'),
            'status_no_process_detail': ('未找到占用进程（共扫描 {} 个进程）', 'No process found (scanned {})'),
            'status_error': ('扫描出错', 'Scan Error'),
            'status_cleared': ('列表已清空', 'List cleared'),
            'status_kill_success': ('成功{} {} 个进程', 'Successfully {} {} processes'),
            'status_scan_progress': ('已扫描 {} 个进程', 'Scanned {} processes'),
            'status_thread_exception': ('检查线程异常：{}', 'Thread exception: {}'),
            
            # 消息框标题
            'msg_warning': ('警告', 'Warning'),
            'msg_error': ('错误', 'Error'),
            'msg_info': ('提示', 'Info'),
            'msg_confirm': ('确认', 'Confirm'),
            'msg_success': ('成功', 'Success'),
            
            # 消息框内容
            'msg_select_file': ('请先选择文件！', 'Please select a file first!'),
            'msg_file_not_exist': ('文件不存在：\n{}', 'File does not exist:\n{}'),
            'msg_no_process_selected': ('请先选择要结束的进程！', 'Please select processes to terminate!'),
            'msg_confirm_kill': ('确定要{}选中的 {} 个进程吗？\n该操作不可撤销！', 'Are you sure to {} {} selected processes?\nThis cannot be undone!'),
            'msg_kill_failed': ('{}进程 PID={} 失败：\n{}', 'Failed to {} process PID={}:\n{}'),
            'msg_scan_no_process': (
                '未扫描到任何进程占用该文件。\n'
                '可能原因：\n'
                '1. 文件确实未被任何程序打开。\n'
                '2. 文件被系统进程占用，需要管理员权限才能查看。\n'
                '3. 路径比较失败，已尝试 samefile 和字符串比较。\n'
                '4. 请以管理员身份重新运行此程序。',
                'No process is holding this file.\n'
                'Possible reasons:\n'
                '1. The file is not opened by any program.\n'
                '2. The file is held by a system process, need admin rights.\n'
                '3. Path comparison failed, tried samefile and string.\n'
                '4. Please run this program as administrator.'
            ),
            'msg_scan_error': ('扫描过程中发生异常：\n{}', 'Exception during scan:\n{}'),
            'msg_invalid_file': ('无效文件', 'Invalid File'),
            'msg_invalid_file_content': ('无法识别文件路径：\n{}', 'Cannot recognize file path:\n{}'),
            
            # 操作动作描述
            'action_terminate': ('终止', 'Terminate'),
            'action_force': ('强制终止', 'Force Kill'),
            'action_terminated': ('终止', 'Terminated'),
            'action_forced': ('强制终止', 'Force Killed'),
        }
        
        self.is_scanning = False
        self.scan_queue = queue.Queue()
        self.total_scanned = 0
        self.translatable_widgets = []  # 存储需要翻译的控件 (widget, key)
        
        self.create_widgets()
        self._set_buttons_state(True)
        self.update_language()  # 应用初始语言
        
        if HAS_DND:
            self._setup_drag_drop()
    
    def _setup_drag_drop(self):
        self.root.drop_target_register(DND_FILES)
        self.root.dnd_bind('<<Drop>>', self.on_drop)
        self.entry_path.drop_target_register(DND_FILES)
        self.entry_path.dnd_bind('<<Drop>>', self.on_drop)
        self.status_var.set(self._('status_drag_hint'))
    
    def on_drop(self, event):
        files = event.data
        if files.startswith('{') and files.endswith('}'):
            files = files[1:-1]
        file_list = files.splitlines()
        if len(file_list) == 1 and ' ' in file_list[0] and not os.path.exists(file_list[0]):
            file_list = file_list[0].split()
        file_list = [f.strip() for f in file_list if f.strip()]
        if not file_list:
            return
        first_file = file_list[0].strip('"').strip("'")
        if os.path.exists(first_file):
            self.file_path.set(first_file)
            self.scan_processes()
        else:
            messagebox.showwarning(self._('msg_warning'), self._('msg_invalid_file_content').format(first_file))
    
    def create_widgets(self):
        # 文件选择区域
        frame_file = ttk.LabelFrame(self.root, padding=10)
        frame_file.pack(fill="x", padx=10, pady=5)
        self._add_translatable(frame_file, 'lbl_file_frame')
        
        self.file_path = tk.StringVar()
        self.file_path.trace_add('write', self._on_path_change)
        
        self.entry_path = ttk.Entry(frame_file, textvariable=self.file_path, width=50)
        self.entry_path.pack(side="left", padx=5)
        
        self.btn_browse = ttk.Button(frame_file, command=self.browse_file)
        self.btn_browse.pack(side="left")
        self._add_translatable(self.btn_browse, 'btn_browse')
        
        # 进程列表区域
        frame_process = ttk.LabelFrame(self.root, padding=10)
        frame_process.pack(fill="both", expand=True, padx=10, pady=5)
        self._add_translatable(frame_process, 'lbl_process_frame')
        
        tree_frame = ttk.Frame(frame_process)
        tree_frame.pack(fill="both", expand=True)
        
        self.tree = ttk.Treeview(tree_frame, columns=("pid", "name"), show="headings", height=12)
        # 列标题将在 update_language 中设置
        self.tree.heading("pid", text="PID")
        self.tree.heading("name", text="Process Name")
        self.tree.column("pid", width=80, anchor="center")
        self.tree.column("name", width=250)
        self._add_translatable(self.tree, 'col_pid', 'pid')
        self._add_translatable(self.tree, 'col_name', 'name')
        
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 操作按钮区域
        frame_actions = ttk.Frame(self.root)
        frame_actions.pack(fill="x", padx=10, pady=5)
        
        row1 = ttk.Frame(frame_actions)
        row1.pack(fill="x", pady=2)
        self.btn_scan = ttk.Button(row1, command=self.scan_processes)
        self.btn_scan.pack(side="left", padx=5)
        self._add_translatable(self.btn_scan, 'btn_scan')
        
        self.btn_clear = ttk.Button(row1, command=self.clear_list)
        self.btn_clear.pack(side="left", padx=5)
        self._add_translatable(self.btn_clear, 'btn_clear')
        
        ttk.Separator(row1, orient="vertical").pack(side="left", fill="y", padx=10)
        
        row2 = ttk.Frame(frame_actions)
        row2.pack(fill="x", pady=2)
        self.btn_kill = ttk.Button(row2, command=self.kill_processes)
        self.btn_kill.pack(side="left", padx=5)
        self._add_translatable(self.btn_kill, 'btn_kill')
        
        self.btn_force = ttk.Button(row2, command=self.force_kill_processes)
        self.btn_force.pack(side="left", padx=5)
        self._add_translatable(self.btn_force, 'btn_force')
        
        # 语言切换按钮（放在右侧）
        self.btn_lang = ttk.Button(row2, command=self.toggle_language)
        self.btn_lang.pack(side="right", padx=5)
        self._add_translatable(self.btn_lang, 'btn_lang')
        
        # 状态栏
        self.status_var = tk.StringVar()
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x", padx=10, pady=(5, 10))
        self._add_translatable(status_bar, 'status_ready')
    
    def _add_translatable(self, widget, key, sub_key=None):
        """记录需要翻译的控件及其对应的键"""
        self.translatable_widgets.append((widget, key, sub_key))
    
    def _get_text(self, key, lang_idx=None):
        """根据当前语言返回文本"""
        if lang_idx is None:
            lang_idx = self.lang_index
        return self.texts[key][lang_idx]
    
    def _set_widget_text(self, widget, text):
        """设置控件的文本，根据控件类型选择属性"""
        if isinstance(widget, ttk.LabelFrame):
            widget.config(text=text)
        elif isinstance(widget, ttk.Button):
            widget.config(text=text)
        elif isinstance(widget, ttk.Label):
            widget.config(text=text)
        elif isinstance(widget, ttk.Treeview):
            # 对于 Treeview，需要设置列标题
            if hasattr(widget, 'heading'):
                # 通过 sub_key 判断是哪一列
                pass  # 在 update_language 中特殊处理
        else:
            # 其他类型
            pass
    
    def update_language(self):
        """更新所有界面文本为当前语言"""
        for widget, key, sub_key in self.translatable_widgets:
            if isinstance(widget, ttk.Treeview):
                if sub_key == 'pid':
                    widget.heading('pid', text=self._get_text('col_pid'))
                elif sub_key == 'name':
                    widget.heading('name', text=self._get_text('col_name'))
            else:
                self._set_widget_text(widget, self._get_text(key))
        # 更新窗口标题
        self.root.title(self._get_text('window_title'))
        # 更新状态栏，如果当前状态是就绪且没有其他消息，则更新为就绪文本
        # 但为了避免覆盖动态状态，不强制更新状态栏文本，只更新初始值
        # 如果状态栏当前显示的是初始就绪文本或拖放提示，则更新
        current_status = self.status_var.get()
        if current_status in [self._get_text('status_ready', 0), self._get_text('status_drag_hint', 0),
                              self._get_text('status_ready', 1), self._get_text('status_drag_hint', 1)]:
            if HAS_DND:
                self.status_var.set(self._get_text('status_drag_hint'))
            else:
                self.status_var.set(self._get_text('status_ready'))
    
    def toggle_language(self):
        """切换语言"""
        self.lang_index = 1 - self.lang_index
        self.lang = 'en' if self.lang_index == 1 else 'zh'
        self.update_language()
        # 更新语言按钮文本（按钮文本会自动更新，因为已注册）
    
    def _on_path_change(self, *args):
        self.clear_list()
    
    def _set_buttons_state(self, enabled):
        state = "normal" if enabled else "disabled"
        self.btn_scan.config(state=state)
        self.btn_kill.config(state=state)
        self.btn_force.config(state=state)
        self.btn_clear.config(state=state)
        # 语言按钮始终保持可用
        self.btn_lang.config(state="normal")
    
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
            messagebox.showwarning(self._('msg_warning'), self._('msg_select_file'))
            return
        
        try:
            abs_path = os.path.realpath(os.path.normpath(file_path))
        except Exception:
            abs_path = file_path
        
        if not os.path.exists(abs_path):
            messagebox.showerror(self._('msg_error'), self._('msg_file_not_exist').format(abs_path))
            return
        
        self.clear_list()
        self.status_var.set(self._('status_scanning'))
        self._set_buttons_state(False)
        self.is_scanning = True
        self.total_scanned = 0
        
        thread = threading.Thread(target=self._scan_thread, args=(abs_path,), daemon=True)
        thread.start()
        self._check_scan_complete()
    
    def _scan_thread(self, target_path):
        results = []
        found_pids = set()
        use_samefile = True
        count = 0
        try:
            procs = psutil.process_iter(attrs=['pid', 'name', 'open_files'])
            for proc in procs:
                count += 1
                if count % 100 == 0:
                    self.scan_queue.put(('progress', count))
                
                try:
                    open_files = proc.info.get('open_files')
                    if not open_files:
                        continue
                    for file_obj in open_files:
                        try:
                            if use_samefile:
                                match = os.path.samefile(file_obj.path, target_path)
                            else:
                                norm_file = os.path.normpath(os.path.realpath(file_obj.path))
                                norm_target = os.path.normpath(target_path)
                                if sys.platform == 'win32':
                                    match = norm_file.lower() == norm_target.lower()
                                else:
                                    match = norm_file == norm_target
                            if match:
                                pid = proc.info['pid']
                                if pid not in found_pids:
                                    found_pids.add(pid)
                                    results.append((pid, proc.info['name']))
                                break
                        except (OSError, ValueError) as e:
                            if use_samefile:
                                print(f"[调试] samefile 失败，切换为字符串比较：{e}")
                                use_samefile = False
                            if not use_samefile:
                                norm_file = os.path.normpath(os.path.realpath(file_obj.path))
                                norm_target = os.path.normpath(target_path)
                                if sys.platform == 'win32':
                                    match = norm_file.lower() == norm_target.lower()
                                else:
                                    match = norm_file == norm_target
                                if match:
                                    pid = proc.info['pid']
                                    if pid not in found_pids:
                                        found_pids.add(pid)
                                        results.append((pid, proc.info['name']))
                                    break
                            continue
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue
                except Exception:
                    continue
        except Exception as e:
            self.scan_queue.put(('error', str(e)))
            return
        
        self.scan_queue.put(('result', results, count))
    
    def _check_scan_complete(self):
        try:
            item = self.scan_queue.get_nowait()
            if item[0] == 'result':
                results = item[1]
                total_count = item[2]
                for pid, name in results:
                    self.tree.insert("", "end", values=(pid, name))
                if results:
                    self.status_var.set(self._('status_scan_complete_detail').format(len(results), total_count))
                    first = self.tree.get_children()
                    if first:
                        self.tree.selection_set(first[0])
                        self.tree.focus(first[0])
                else:
                    self.status_var.set(self._('status_no_process_detail').format(total_count))
                    messagebox.showinfo(self._('msg_info'), self._('msg_scan_no_process'))
                self.is_scanning = False
                self._set_buttons_state(True)
            elif item[0] == 'progress':
                count = item[1]
                self.status_var.set(self._('status_scan_progress').format(count))
                if self.is_scanning:
                    self.root.after(100, self._check_scan_complete)
                return
            elif item[0] == 'error':
                messagebox.showerror(self._('msg_error'), self._('msg_scan_error').format(item[1]))
                self.status_var.set(self._('status_error'))
                self.is_scanning = False
                self._set_buttons_state(True)
        except queue.Empty:
            if self.is_scanning:
                self.root.after(100, self._check_scan_complete)
            return
        except Exception as e:
            self.status_var.set(self._('status_thread_exception').format(e))
            self.is_scanning = False
            self._set_buttons_state(True)
    
    def kill_processes(self):
        self._kill_selected(force=False)
    
    def force_kill_processes(self):
        self._kill_selected(force=True)
    
    def _kill_selected(self, force):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning(self._('msg_warning'), self._('msg_no_process_selected'))
            return
        
        action_key = 'action_force' if force else 'action_terminate'
        action = self._(action_key)
        action_past = self._('action_forced' if force else 'action_terminated')
        
        if not messagebox.askyesno(self._('msg_confirm'), self._('msg_confirm_kill').format(action, len(selected))):
            return
        
        success_count = 0
        for item in selected:
            pid = int(self.tree.item(item, "values")[0])
            try:
                proc = psutil.Process(pid)
                if force:
                    proc.kill()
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
                messagebox.showerror(self._('msg_error'), self._('msg_kill_failed').format(action, pid, e))
        
        self.status_var.set(self._('status_kill_success').format(action_past, success_count))
    
    def clear_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.status_var.set(self._('status_cleared'))
    
    def _(self, key):
        """快捷获取当前语言文本"""
        return self.texts[key][self.lang_index]


if __name__ == "__main__":
    if HAS_DND:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()
    app = FileLockerApp(root)
    root.mainloop()
