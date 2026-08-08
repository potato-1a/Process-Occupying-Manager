import sys
import os
import psutil
import tempfile
import ctypes
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QStatusBar, QFileDialog, QMessageBox, QComboBox,
    QGroupBox, QProgressBar, QDialog, QDialogButtonBox, QSlider,
    QColorDialog, QCheckBox, QTabWidget, QTextEdit
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSettings, QCoreApplication
from PyQt6.QtGui import QColor, QDesktopServices
from PyQt6.QtCore import QUrl

# ---------- 默认主题生成器：高饱和度 ----------
def generate_themes(saturation_offset=0, lightness_offset=0, custom_main=None, custom_second=None):
    """
    生成 50 套高饱和度渐变主题
    saturation_offset: -20 ~ +20 饱和度微调
    lightness_offset: -20 ~ +20 亮度微调
    custom_main, custom_second: 自定义主色/辅色 QColor，若提供则覆盖自动生成
    """
    themes = {}
    if custom_main and custom_second:
        # 自定义双色主题
        main_color = custom_main
        second_color = custom_second
        name = "自定义主题"
        themes[name] = build_qss(main_color, second_color)
        return themes
    
    # 基础色相列表（高饱和）
    base_hues = [
        (0, 'Red'), (15, 'Orange'), (45, 'Amber'), (60, 'Yellow'),
        (120, 'Green'), (180, 'Cyan'), (210, 'Blue'), (270, 'Purple'), (330, 'Pink')
    ]
    
    for i in range(50):
        base_idx = i % len(base_hues)
        hue_shift = (i // len(base_hues)) * 8
        hue = (base_hues[base_idx][0] + hue_shift) % 360
        # 高饱和度 80~100
        sat = 85 + (i % 15) + saturation_offset
        sat = max(60, min(100, sat))
        # 亮度 50~80
        light = 60 + (i % 20) + lightness_offset
        light = max(40, min(85, light))
        name = f"{base_hues[base_idx][1]} {i+1}"
        
        main_color = QColor.fromHsv(hue, sat, light)
        second_color = QColor.fromHsv((hue + 30) % 360, sat-5, light-15)
        themes[name] = build_qss(main_color, second_color)
    return themes

def build_qss(main_color, second_color):
    """根据主色和辅色生成完整 QSS"""
    bg_color = QColor.fromHsv(main_color.hue(), max(20, main_color.saturation()//2), min(255, main_color.lightness()+15))
    text_color = QColor(0,0,0) if main_color.lightness() > 60 else QColor(255,255,255)
    button_bg = QColor.fromHsv(main_color.hue(), main_color.saturation()-15, main_color.lightness()+5)
    hover_bg = QColor.fromHsv(main_color.hue(), main_color.saturation(), main_color.lightness()+10)
    pressed_bg = QColor.fromHsv(main_color.hue(), main_color.saturation()+10, main_color.lightness()-10)
    table_alt = QColor.fromHsv(main_color.hue(), max(10, main_color.saturation()//2), main_color.lightness()-5)
    header_bg = QColor.fromHsv(main_color.hue(), main_color.saturation()-10, main_color.lightness()-5)
    
    return f"""
    QWidget {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                    stop:0 {main_color.name()},
                                    stop:1 {second_color.name()});
        color: {text_color.name()};
    }}
    QPushButton {{
        background-color: {button_bg.name()};
        border: 1px solid {second_color.name()};
        padding: 5px;
        border-radius: 5px;
        color: {text_color.name()};
    }}
    QPushButton:hover {{
        background-color: {hover_bg.name()};
    }}
    QPushButton:pressed {{
        background-color: {pressed_bg.name()};
    }}
    QTableWidget {{
        background-color: {bg_color.name()};
        alternate-background-color: {table_alt.name()};
        gridline-color: {second_color.name()};
        color: {text_color.name()};
    }}
    QHeaderView::section {{
        background-color: {header_bg.name()};
        color: {text_color.name()};
        padding: 4px;
    }}
    QLineEdit {{
        background-color: {bg_color.name()};
        border: 1px solid {second_color.name()};
        border-radius: 3px;
        padding: 3px;
        color: {text_color.name()};
    }}
    QGroupBox {{
        font-weight: bold;
        border: 1px solid {second_color.name()};
        border-radius: 5px;
        margin-top: 10px;
        color: {text_color.name()};
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        left: 10px;
        padding: 0 5px;
    }}
    QStatusBar {{
        background-color: {second_color.name()};
        color: {text_color.name()};
    }}
    QComboBox {{
        background-color: {bg_color.name()};
        border: 1px solid {second_color.name()};
        border-radius: 3px;
        padding: 3px;
        color: {text_color.name()};
    }}
    QComboBox::drop-down {{
        border: none;
    }}
    QComboBox::down-arrow {{
        image: none;
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 4px solid {text_color.name()};
        margin-right: 5px;
    }}
    QSlider::groove:horizontal {{
        border: 1px solid {second_color.name()};
        height: 6px;
        background: {bg_color.name()};
        border-radius: 3px;
    }}
    QSlider::handle:horizontal {{
        background: {main_color.name()};
        border: 1px solid {second_color.name()};
        width: 14px;
        height: 14px;
        margin: -5px 0;
        border-radius: 7px;
    }}
    """

# ---------- 多语言 ----------
LANG = {
    'zh': {
        'window_title': '文件占用管理器 (PyQt6)',
        'file_group': '选择文件',
        'browse': '浏览...',
        'process_group': '占用进程列表',
        'col_pid': 'PID',
        'col_name': '进程名称',
        'scan': '扫描占用',
        'clear': '清空列表',
        'terminate': '结束进程 (优雅)',
        'force_kill': '强制结束进程',
        'lang': '切换语言',
        'theme': '选择主题',
        'debug': '调试信息',
        'settings': '设置',
        'about': '关于',
        'status_ready': '就绪',
        'status_drag_hint': '就绪 — 可拖放文件至此窗口',
        'status_scanning': '正在扫描... (已扫描 {} 个进程)',
        'status_scan_complete': '扫描完成，找到 {} 个进程 (共扫描 {} 个)',
        'status_no_process': '未找到进程 (共扫描 {} 个)',
        'status_cleared': '列表已清空',
        'status_kill_success': '成功{} {} 个进程',
        'status_debug': '调试信息已写入 {}',
        'msg_select_file': '请先选择文件！',
        'msg_file_not_exist': '文件不存在：\n{}',
        'msg_no_process_selected': '请先选择要结束的进程！',
        'msg_confirm_kill': '确定要{}选中的 {} 个进程吗？\n该操作不可撤销！',
        'msg_kill_failed': '{}进程 PID={} 失败：\n{}',
        'msg_scan_no_process': '未扫描到任何进程占用该文件。\n可能原因及建议：\n1. 文件确实未被任何程序打开。\n2. 需要管理员权限 → 请以管理员身份重新运行。\n3. 路径包含特殊字符或为网络路径 → 尝试复制到本地。\n4. 某些系统级文件句柄需要更高权限。\n5. 可点击“调试信息”查看详细扫描日志。',
        'msg_scan_error': '扫描异常：{}',
        'msg_invalid_file': '无效文件路径',
        'msg_invalid_file_content': '无法识别路径：{}',
        'msg_not_admin': '未以管理员身份运行',
        'msg_not_admin_content': '建议以管理员身份运行此程序，否则可能无法检测到某些进程的文件占用。\n请右键点击本程序，选择“以管理员身份运行”。',
        'action_terminate': '终止',
        'action_force': '强制终止',
        'action_terminated': '终止',
        'action_forced': '强制终止',
        'settings_title': '设置',
        'settings_tab_theme': '主题',
        'settings_tab_about': '关于',
        'settings_saturation': '饱和度偏移:',
        'settings_lightness': '亮度偏移:',
        'settings_custom': '自定义颜色',
        'settings_main_color': '主色',
        'settings_second_color': '辅色',
        'settings_apply': '应用',
        'settings_reset': '恢复默认',
        'about_title': '关于',
        'about_text': '文件占用管理器 v8.0\n\n基于 PyQt6 + psutil 开发\n功能：查看并结束占用指定文件的进程\n\n作者：鼠王啊烈\n开源协议：MIT',
        'about_github': '访问 GitHub',
    },
    'en': {
        'window_title': 'File Locker Manager (PyQt6)',
        'file_group': 'Select File',
        'browse': 'Browse...',
        'process_group': 'Process List',
        'col_pid': 'PID',
        'col_name': 'Process Name',
        'scan': 'Scan',
        'clear': 'Clear',
        'terminate': 'Terminate (Graceful)',
        'force_kill': 'Force Kill',
        'lang': 'Switch Language',
        'theme': 'Select Theme',
        'debug': 'Debug Info',
        'settings': 'Settings',
        'about': 'About',
        'status_ready': 'Ready',
        'status_drag_hint': 'Ready — Drag file here',
        'status_scanning': 'Scanning... ({} processes scanned)',
        'status_scan_complete': 'Complete, found {} processes (scanned {})',
        'status_no_process': 'No process found (scanned {})',
        'status_cleared': 'List cleared',
        'status_kill_success': 'Successfully {} {} processes',
        'status_debug': 'Debug info written to {}',
        'msg_select_file': 'Please select a file first!',
        'msg_file_not_exist': 'File does not exist:\n{}',
        'msg_no_process_selected': 'Select processes to terminate!',
        'msg_confirm_kill': 'Confirm to {} {} selected processes?',
        'msg_kill_failed': 'Failed to {} process PID={}:\n{}',
        'msg_scan_no_process': 'No process found holding this file.\nPossible reasons:\n1. File is indeed not opened.\n2. Need admin rights → run as administrator.\n3. Path has special chars or network path → copy locally.\n4. Some system files need higher privileges.\n5. Click "Debug Info" for detailed log.',
        'msg_scan_error': 'Scan error: {}',
        'msg_invalid_file': 'Invalid file path',
        'msg_invalid_file_content': 'Cannot recognize: {}',
        'msg_not_admin': 'Not running as Administrator',
        'msg_not_admin_content': 'It is recommended to run this program as Administrator, otherwise some file locks may not be detected.\nRight-click the program and select "Run as administrator".',
        'action_terminate': 'Terminate',
        'action_force': 'Force Kill',
        'action_terminated': 'Terminated',
        'action_forced': 'Force Killed',
        'settings_title': 'Settings',
        'settings_tab_theme': 'Theme',
        'settings_tab_about': 'About',
        'settings_saturation': 'Saturation offset:',
        'settings_lightness': 'Lightness offset:',
        'settings_custom': 'Custom Colors',
        'settings_main_color': 'Main Color',
        'settings_second_color': 'Secondary Color',
        'settings_apply': 'Apply',
        'settings_reset': 'Reset Defaults',
        'about_title': 'About',
        'about_text': 'File Locker Manager v2.0\n\nBuilt with PyQt6 + psutil\nFunction: View and kill processes locking a file\n\nAuthor: Your Name\nLicense: MIT',
        'about_github': 'Visit GitHub',
    }
}

# ---------- 扫描线程（同前） ----------
class ScanThread(QThread):
    progress = pyqtSignal(int)
    result = pyqtSignal(list, int)
    error = pyqtSignal(str)
    def __init__(self, target_path):
        super().__init__()
        self.target_path = target_path
    def run(self):
        results = []
        found_pids = set()
        count = 0
        target_variants = self.get_path_variants(self.target_path)
        try:
            procs = psutil.process_iter(attrs=['pid', 'name', 'open_files'])
            for proc in procs:
                count += 1
                if count % 50 == 0:
                    self.progress.emit(count)
                try:
                    open_files = proc.info.get('open_files')
                    if not open_files:
                        continue
                    pid = proc.info['pid']
                    proc_name = proc.info['name']
                    for file_obj in open_files:
                        if self.compare_path(file_obj.path, target_variants):
                            if pid not in found_pids:
                                found_pids.add(pid)
                                results.append((pid, proc_name))
                            break
                except:
                    continue
        except Exception as e:
            self.error.emit(str(e))
            return
        self.result.emit(results, count)
    @staticmethod
    def get_path_variants(path):
        variants = [path, os.path.normpath(path), os.path.realpath(path)]
        if sys.platform == 'win32':
            try:
                import ctypes.wintypes
                GetShortPathNameW = ctypes.windll.kernel32.GetShortPathNameW
                GetShortPathNameW.argtypes = [ctypes.wintypes.LPCWSTR, ctypes.wintypes.LPWSTR, ctypes.wintypes.DWORD]
                GetShortPathNameW.restype = ctypes.wintypes.DWORD
                buffer = ctypes.create_unicode_buffer(ctypes.wintypes.MAX_PATH)
                length = GetShortPathNameW(path, buffer, ctypes.wintypes.MAX_PATH)
                if length > 0:
                    variants.append(buffer.value)
            except:
                pass
        variants = [v.rstrip('\\/') for v in variants]
        seen = set()
        result = []
        for v in variants:
            if v not in seen:
                seen.add(v)
                result.append(v)
        return result
    @staticmethod
    def compare_path(file_path, target_variants):
        if not file_path:
            return False
        file_path = file_path.rstrip('\\/')
        for t in target_variants:
            if file_path == t:
                return True
        try:
            norm_file = os.path.normpath(os.path.realpath(file_path))
            for t in target_variants:
                if norm_file == t:
                    return True
        except:
            pass
        if sys.platform == 'win32':
            file_lower = file_path.lower()
            for t in target_variants:
                if file_lower == t.lower():
                    return True
        try:
            for t in target_variants:
                if os.path.samefile(file_path, t):
                    return True
        except:
            pass
        return False

# ---------- 设置对话框 ----------
class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.setWindowTitle(self.tr('settings_title'))
        self.resize(500, 400)
        
        self.settings = QSettings('YourCompany', 'FileLocker')
        
        # 读取当前设置
        self.sat_offset = int(self.settings.value('sat_offset', 0))
        self.light_offset = int(self.settings.value('light_offset', 0))
        custom_main_hex = self.settings.value('custom_main', None)
        custom_second_hex = self.settings.value('custom_second', None)
        self.custom_main = QColor(custom_main_hex) if custom_main_hex else None
        self.custom_second = QColor(custom_second_hex) if custom_second_hex else None
        self.use_custom = bool(custom_main_hex and custom_second_hex)
        
        self.init_ui()
        self.update_preview()
    
    def tr(self, key):
        return LANG[self.parent.lang].get(key, key)
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # 标签页
        tabs = QTabWidget()
        layout.addWidget(tabs)
        
        # ----- 主题设置 -----
        theme_tab = QWidget()
        tabs.addTab(theme_tab, self.tr('settings_tab_theme'))
        theme_layout = QVBoxLayout(theme_tab)
        
        # 饱和度滑块
        sat_layout = QHBoxLayout()
        sat_layout.addWidget(QLabel(self.tr('settings_saturation')))
        self.sat_slider = QSlider(Qt.Orientation.Horizontal)
        self.sat_slider.setRange(-20, 20)
        self.sat_slider.setValue(self.sat_offset)
        self.sat_slider.valueChanged.connect(self.on_slider_changed)
        self.sat_label = QLabel(str(self.sat_offset))
        sat_layout.addWidget(self.sat_slider)
        sat_layout.addWidget(self.sat_label)
        theme_layout.addLayout(sat_layout)
        
        # 亮度滑块
        light_layout = QHBoxLayout()
        light_layout.addWidget(QLabel(self.tr('settings_lightness')))
        self.light_slider = QSlider(Qt.Orientation.Horizontal)
        self.light_slider.setRange(-20, 20)
        self.light_slider.setValue(self.light_offset)
        self.light_slider.valueChanged.connect(self.on_slider_changed)
        self.light_label = QLabel(str(self.light_offset))
        light_layout.addWidget(self.light_slider)
        light_layout.addWidget(self.light_label)
        theme_layout.addLayout(light_layout)
        
        # 自定义颜色
        custom_group = QGroupBox(self.tr('settings_custom'))
        custom_layout = QVBoxLayout(custom_group)
        theme_layout.addWidget(custom_group)
        
        color_row1 = QHBoxLayout()
        self.main_color_btn = QPushButton(self.tr('settings_main_color'))
        self.main_color_btn.clicked.connect(lambda: self.pick_color('main'))
        self.main_color_preview = QLabel()
        self.main_color_preview.setFixedSize(50, 20)
        self.main_color_preview.setStyleSheet(f"background-color: {self.custom_main.name() if self.custom_main else 'transparent'}; border:1px solid #888;")
        color_row1.addWidget(self.main_color_btn)
        color_row1.addWidget(self.main_color_preview)
        custom_layout.addLayout(color_row1)
        
        color_row2 = QHBoxLayout()
        self.second_color_btn = QPushButton(self.tr('settings_second_color'))
        self.second_color_btn.clicked.connect(lambda: self.pick_color('second'))
        self.second_color_preview = QLabel()
        self.second_color_preview.setFixedSize(50, 20)
        self.second_color_preview.setStyleSheet(f"background-color: {self.custom_second.name() if self.custom_second else 'transparent'}; border:1px solid #888;")
        color_row2.addWidget(self.second_color_btn)
        color_row2.addWidget(self.second_color_preview)
        custom_layout.addLayout(color_row2)
        
        self.clear_custom_cb = QCheckBox("使用自定义颜色 (覆盖所有主题)")
        self.clear_custom_cb.setChecked(self.use_custom)
        custom_layout.addWidget(self.clear_custom_cb)
        
        # 预览区
        preview_group = QGroupBox("预览")
        preview_layout = QVBoxLayout(preview_group)
        self.preview_label = QLabel("预览文本")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_layout.addWidget(self.preview_label)
        theme_layout.addWidget(preview_group)
        
        # 按钮
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Reset)
        button_box.button(QDialogButtonBox.StandardButton.Reset).setText(self.tr('settings_reset'))
        button_box.accepted.connect(self.accept_settings)
        button_box.rejected.connect(self.reject)
        button_box.button(QDialogButtonBox.StandardButton.Reset).clicked.connect(self.reset_defaults)
        layout.addWidget(button_box)
        
        # ----- 关于页面（作为设置的一部分） -----
        about_tab = QWidget()
        tabs.addTab(about_tab, self.tr('settings_tab_about'))
        about_layout = QVBoxLayout(about_tab)
        about_text = QTextEdit()
        about_text.setReadOnly(True)
        about_text.setPlainText(self.tr('about_text'))
        about_layout.addWidget(about_text)
        github_btn = QPushButton(self.tr('about_github'))
        github_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("https://github.com/potato-1a/Process-Occupying-Manager")))
        about_layout.addWidget(github_btn)
    
    def on_slider_changed(self):
        self.sat_offset = self.sat_slider.value()
        self.light_offset = self.light_slider.value()
        self.sat_label.setText(str(self.sat_offset))
        self.light_label.setText(str(self.light_offset))
        self.update_preview()
    
    def pick_color(self, role):
        current = self.custom_main if role == 'main' else self.custom_second
        if not current:
            current = QColor(255, 0, 0) if role == 'main' else QColor(0, 0, 255)
        color = QColorDialog.getColor(current, self, f"Select {role} color")
        if color.isValid():
            if role == 'main':
                self.custom_main = color
                self.main_color_preview.setStyleSheet(f"background-color: {color.name()}; border:1px solid #888;")
            else:
                self.custom_second = color
                self.second_color_preview.setStyleSheet(f"background-color: {color.name()}; border:1px solid #888;")
            self.use_custom = True
            self.clear_custom_cb.setChecked(True)
            self.update_preview()
    
    def update_preview(self):
        # 生成预览 QSS
        if self.use_custom and self.custom_main and self.custom_second:
            qss = build_qss(self.custom_main, self.custom_second)
        else:
            # 用当前偏移生成临时主题（取第一个主题作为样本）
            temp_themes = generate_themes(self.sat_offset, self.light_offset)
            if temp_themes:
                qss = list(temp_themes.values())[0]
            else:
                qss = ""
        self.preview_label.setStyleSheet(qss)
        # 在预览标签上应用样式
        self.preview_label.setStyleSheet(qss + "QLabel { padding: 10px; }")
    
    def reset_defaults(self):
        self.sat_slider.setValue(0)
        self.light_slider.setValue(0)
        self.custom_main = None
        self.custom_second = None
        self.use_custom = False
        self.clear_custom_cb.setChecked(False)
        self.main_color_preview.setStyleSheet("background-color: transparent; border:1px solid #888;")
        self.second_color_preview.setStyleSheet("background-color: transparent; border:1px solid #888;")
        self.update_preview()
    
    def accept_settings(self):
        # 保存设置
        self.settings.setValue('sat_offset', self.sat_slider.value())
        self.settings.setValue('light_offset', self.light_slider.value())
        if self.clear_custom_cb.isChecked() and self.custom_main and self.custom_second:
            self.settings.setValue('custom_main', self.custom_main.name())
            self.settings.setValue('custom_second', self.custom_second.name())
        else:
            self.settings.remove('custom_main')
            self.settings.remove('custom_second')
        self.accept()

# ---------- 主窗口 ----------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.lang = 'zh'
        self.debug_log = []
        self.scan_thread = None
        self.is_scanning = False
        self.settings = QSettings('YourCompany', 'FileLocker')
        self.load_settings()
        self.themes = generate_themes(self.sat_offset, self.light_offset)
        # 如果有自定义颜色，插入到主题列表开头
        custom_main_hex = self.settings.value('custom_main', None)
        custom_second_hex = self.settings.value('custom_second', None)
        if custom_main_hex and custom_second_hex:
            main_c = QColor(custom_main_hex)
            second_c = QColor(custom_second_hex)
            custom_qss = build_qss(main_c, second_c)
            self.themes = {"自定义主题": custom_qss, **self.themes}
        
        self.theme_names = list(self.themes.keys())
        self.current_theme = self.settings.value('current_theme', self.theme_names[0])
        if self.current_theme not in self.theme_names:
            self.current_theme = self.theme_names[0]
        
        self.check_admin()
        self.init_ui()
        self.apply_theme(self.current_theme)
        self.update_texts()
        self.setup_drag_drop()
    
    def load_settings(self):
        self.sat_offset = int(self.settings.value('sat_offset', 0))
        self.light_offset = int(self.settings.value('light_offset', 0))
        lang_setting = self.settings.value('lang', 'zh')
        self.lang = lang_setting if lang_setting in ['zh', 'en'] else 'zh'
    
    def save_current_theme(self):
        self.settings.setValue('current_theme', self.current_theme)
        self.settings.setValue('lang', self.lang)
    
    def check_admin(self):
        try:
            is_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
        except:
            is_admin = os.geteuid() == 0 if hasattr(os, 'geteuid') else False
        if not is_admin:
            QMessageBox.warning(self, self.tr('msg_not_admin'), self.tr('msg_not_admin_content'))
    
    def init_ui(self):
        self.setWindowTitle('文件占用管理器')
        self.setMinimumSize(750, 550)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(10)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # 文件选择
        file_group = QGroupBox()
        file_group.setObjectName('file_group')
        layout.addWidget(file_group)
        file_layout = QHBoxLayout(file_group)
        self.file_edit = QLineEdit()
        self.file_edit.setPlaceholderText('请选择文件或拖放至此...')
        self.browse_btn = QPushButton()
        self.browse_btn.clicked.connect(self.browse_file)
        file_layout.addWidget(self.file_edit, 1)
        file_layout.addWidget(self.browse_btn)
        
        # 进程列表
        process_group = QGroupBox()
        process_group.setObjectName('process_group')
        layout.addWidget(process_group, 1)
        process_layout = QVBoxLayout(process_group)
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(['PID', 'Process Name'])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.ExtendedSelection)
        process_layout.addWidget(self.table)
        
        # 按钮行
        btn_layout = QHBoxLayout()
        layout.addLayout(btn_layout)
        self.scan_btn = QPushButton()
        self.scan_btn.clicked.connect(self.scan_processes)
        self.clear_btn = QPushButton()
        self.clear_btn.clicked.connect(self.clear_list)
        self.terminate_btn = QPushButton()
        self.terminate_btn.clicked.connect(lambda: self.kill_selected(False))
        self.force_btn = QPushButton()
        self.force_btn.clicked.connect(lambda: self.kill_selected(True))
        btn_layout.addWidget(self.scan_btn)
        btn_layout.addWidget(self.clear_btn)
        btn_layout.addWidget(self.terminate_btn)
        btn_layout.addWidget(self.force_btn)
        btn_layout.addStretch()
        
        # 主题下拉
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(self.theme_names)
        self.theme_combo.setCurrentText(self.current_theme)
        self.theme_combo.currentTextChanged.connect(self.on_theme_changed)
        btn_layout.addWidget(QLabel())
        btn_layout.addWidget(self.theme_combo)
        
        # 设置按钮
        self.settings_btn = QPushButton()
        self.settings_btn.clicked.connect(self.open_settings)
        btn_layout.addWidget(self.settings_btn)
        
        # 语言切换
        self.lang_btn = QPushButton()
        self.lang_btn.clicked.connect(self.toggle_language)
        btn_layout.addWidget(self.lang_btn)
        
        # 调试按钮
        self.debug_btn = QPushButton()
        self.debug_btn.clicked.connect(self.show_debug)
        btn_layout.addWidget(self.debug_btn)
        
        # 关于按钮
        self.about_btn = QPushButton()
        self.about_btn.clicked.connect(self.show_about)
        btn_layout.addWidget(self.about_btn)
        
        # 状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_label = QLabel()
        self.status_bar.addWidget(self.status_label)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)
        
        self.file_edit.textChanged.connect(self.clear_list)
    
    def setup_drag_drop(self):
        self.setAcceptDrops(True)
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.accept()
        else:
            event.ignore()
    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            if os.path.exists(path):
                self.file_edit.setText(path)
                self.scan_processes()
            else:
                QMessageBox.warning(self, self.tr('msg_invalid_file'), self.tr('msg_invalid_file_content').format(path))
    
    def tr(self, key):
        return LANG[self.lang].get(key, key)
    
    def update_texts(self):
        self.setWindowTitle(self.tr('window_title'))
        self.findChild(QGroupBox, 'file_group').setTitle(self.tr('file_group'))
        self.findChild(QGroupBox, 'process_group').setTitle(self.tr('process_group'))
        self.browse_btn.setText(self.tr('browse'))
        self.scan_btn.setText(self.tr('scan'))
        self.clear_btn.setText(self.tr('clear'))
        self.terminate_btn.setText(self.tr('terminate'))
        self.force_btn.setText(self.tr('force_kill'))
        self.settings_btn.setText(self.tr('settings'))
        self.lang_btn.setText(self.tr('lang'))
        self.debug_btn.setText(self.tr('debug'))
        self.about_btn.setText(self.tr('about'))
        self.table.setHorizontalHeaderLabels([self.tr('col_pid'), self.tr('col_name')])
        if not self.is_scanning and self.status_label.text() in ['就绪', 'Ready', '']:
            self.status_label.setText(self.tr('status_ready'))
    
    def toggle_language(self):
        self.lang = 'en' if self.lang == 'zh' else 'zh'
        self.settings.setValue('lang', self.lang)
        self.update_texts()
    
    def on_theme_changed(self, theme_name):
        self.current_theme = theme_name
        self.apply_theme(theme_name)
        self.save_current_theme()
    
    def apply_theme(self, theme_name):
        if theme_name in self.themes:
            self.setStyleSheet(self.themes[theme_name])
    
    def browse_file(self):
        path, _ = QFileDialog.getOpenFileName(self, self.tr('browse'), '', 'All Files (*.*)')
        if path:
            self.file_edit.setText(path)
            self.scan_processes()
    
    def scan_processes(self):
        if self.is_scanning:
            return
        path = self.file_edit.text().strip()
        if not path:
            QMessageBox.warning(self, self.tr('msg_select_file'), self.tr('msg_select_file'))
            return
        try:
            abs_path = os.path.realpath(os.path.normpath(path))
        except:
            abs_path = path
        if not os.path.exists(abs_path):
            QMessageBox.critical(self, self.tr('msg_file_not_exist'), self.tr('msg_file_not_exist').format(abs_path))
            return
        self.clear_list()
        self.debug_log = [f"Target: {abs_path}"]
        self.set_buttons_enabled(False)
        self.is_scanning = True
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.status_label.setText(self.tr('status_scanning').format(0))
        self.scan_thread = ScanThread(abs_path)
        self.scan_thread.progress.connect(self.on_scan_progress)
        self.scan_thread.result.connect(self.on_scan_result)
        self.scan_thread.error.connect(self.on_scan_error)
        self.scan_thread.start()
    
    def on_scan_progress(self, count):
        self.status_label.setText(self.tr('status_scanning').format(count))
        self.progress_bar.setRange(0, 0)
    def on_scan_result(self, results, total):
        self.progress_bar.setVisible(False)
        self.progress_bar.setRange(0, 100)
        for pid, name in results:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(str(pid)))
            self.table.setItem(row, 1, QTableWidgetItem(name))
        if results:
            self.status_label.setText(self.tr('status_scan_complete').format(len(results), total))
        else:
            self.status_label.setText(self.tr('status_no_process').format(total))
            QMessageBox.information(self, self.tr('msg_scan_no_process'), self.tr('msg_scan_no_process'))
        self.is_scanning = False
        self.set_buttons_enabled(True)
        self.scan_thread = None
    def on_scan_error(self, err):
        self.progress_bar.setVisible(False)
        self.status_label.setText(self.tr('msg_scan_error').format(''))
        QMessageBox.critical(self, self.tr('msg_scan_error'), self.tr('msg_scan_error').format(err))
        self.is_scanning = False
        self.set_buttons_enabled(True)
        self.scan_thread = None
    
    def kill_selected(self, force):
        if self.is_scanning:
            return
        selected = self.table.selectionModel().selectedRows()
        if not selected:
            QMessageBox.warning(self, self.tr('msg_no_process_selected'), self.tr('msg_no_process_selected'))
            return
        action = self.tr('action_force') if force else self.tr('action_terminate')
        action_past = self.tr('action_forced') if force else self.tr('action_terminated')
        if QMessageBox.question(self, self.tr('action_terminate'), 
                                self.tr('msg_confirm_kill').format(action, len(selected))) != QMessageBox.StandardButton.Yes:
            return
        success = 0
        rows = sorted([r.row() for r in selected], reverse=True)
        for row in rows:
            pid = int(self.table.item(row, 0).text())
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
                self.table.removeRow(row)
                success += 1
            except psutil.NoSuchProcess:
                self.table.removeRow(row)
                success += 1
            except Exception as e:
                QMessageBox.critical(self, self.tr('msg_kill_failed'), self.tr('msg_kill_failed').format(action, pid, e))
        self.status_label.setText(self.tr('status_kill_success').format(action_past, success))
    
    def clear_list(self):
        self.table.setRowCount(0)
        if not self.is_scanning:
            self.status_label.setText(self.tr('status_cleared'))
    
    def show_debug(self):
        if not self.debug_log:
            QMessageBox.information(self, self.tr('debug'), 'No debug info yet.')
            return
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
                f.write('\n'.join(self.debug_log))
                f.close()
                os.startfile(f.name)
                self.status_label.setText(self.tr('status_debug').format(f.name))
        except Exception as e:
            QMessageBox.critical(self, 'Error', f'Failed to open debug log: {e}')
    
    def set_buttons_enabled(self, enabled):
        for btn in (self.scan_btn, self.clear_btn, self.terminate_btn, self.force_btn, self.browse_btn):
            btn.setEnabled(enabled)
    
    def open_settings(self):
        dialog = SettingsDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            # 重新加载设置并刷新主题
            self.sat_offset = int(self.settings.value('sat_offset', 0))
            self.light_offset = int(self.settings.value('light_offset', 0))
            custom_main = self.settings.value('custom_main', None)
            custom_second = self.settings.value('custom_second', None)
            # 重新生成主题
            self.themes = generate_themes(self.sat_offset, self.light_offset)
            if custom_main and custom_second:
                main_c = QColor(custom_main)
                second_c = QColor(custom_second)
                custom_qss = build_qss(main_c, second_c)
                self.themes = {"自定义主题": custom_qss, **self.themes}
            self.theme_names = list(self.themes.keys())
            self.theme_combo.clear()
            self.theme_combo.addItems(self.theme_names)
            # 保留当前选择的主题，如果不存在则选第一个
            if self.current_theme in self.theme_names:
                self.theme_combo.setCurrentText(self.current_theme)
            else:
                self.current_theme = self.theme_names[0]
                self.theme_combo.setCurrentIndex(0)
            self.apply_theme(self.current_theme)
            self.save_current_theme()
    
    def show_about(self):
        about_text = self.tr('about_text')
        QMessageBox.about(self, self.tr('about_title'), about_text)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
