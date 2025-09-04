import tkinter as tk
from tkinter import filedialog, messagebox, ttk, scrolledtext
import os
import shutil
import subprocess
import threading
import datetime
import re
import time
import queue

class GaussianUI:
    def __init__(self, root):
        self.root = root
        self.root.title("照片3D可视化")
        self.root.geometry("900x700")
        
        # 设置根窗口可调整大小
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # 创建主框架
        self.main_frame = ttk.Frame(root, padding="15")
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.main_frame.columnconfigure(0, weight=1)
        self.main_frame.columnconfigure(1, weight=1)
        
        # 创建标题标签
        title_label = ttk.Label(self.main_frame, text="照片3D可视化", font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 15))
        
        # 设置样式
        style = ttk.Style()
        style.configure('TButton', font=('Arial', 10))
        style.configure('TLabel', font=('Arial', 10))
        style.configure('Header.TLabel', font=('Arial', 11, 'bold'))
        
        # 分隔标签
        ttk.Label(self.main_frame, text="数据准备", style='Header.TLabel').grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(10, 5))
        
        # 步骤1：选择照片文件夹
        ttk.Label(self.main_frame, text="步骤1: 选择包含图片的文件夹").grid(row=2, column=0, sticky=tk.W)
        self.photo_button = ttk.Button(self.main_frame, text="选择文件夹", command=self.select_photos)
        self.photo_button.grid(row=2, column=1, pady=5, sticky=tk.E)
        
        # 显示选择的文件夹路径
        self.path_var = tk.StringVar(value="未选择文件夹")
        ttk.Label(self.main_frame, textvariable=self.path_var, foreground="blue").grid(row=3, column=0, columnspan=2, sticky=tk.W)
        
        # 缩放配置
        ttk.Label(self.main_frame, text="步骤2: 图片缩放设置").grid(row=4, column=0, sticky=tk.W)
        
        # 缩放配置框架
        resize_frame = ttk.Frame(self.main_frame)
        resize_frame.grid(row=4, column=1, pady=5, sticky=tk.E)
        
        ttk.Label(resize_frame, text="尺寸:").pack(side=tk.LEFT)
        self.resize_var = tk.StringVar(value="800x800")
        self.resize_entry = ttk.Entry(resize_frame, textvariable=self.resize_var, width=10)
        self.resize_entry.pack(side=tk.LEFT, padx=5)
        
        self.resize_button = ttk.Button(resize_frame, text="开始缩放", command=self.resize_photos)
        self.resize_button.pack(side=tk.LEFT, padx=5)
        
        # 是否使用WSL - 首先检测WSL是否可用
        is_wsl_available = self.check_wsl_available()
        self.use_wsl_var = tk.BooleanVar(value=is_wsl_available)
        self.wsl_check = ttk.Checkbutton(self.main_frame, text="使用WSL执行命令", variable=self.use_wsl_var)
        self.wsl_check.grid(row=5, column=0, sticky=tk.W, pady=5)
        
        # 分隔标签
        ttk.Label(self.main_frame, text="处理与训练", style='Header.TLabel').grid(row=6, column=0, columnspan=2, sticky=tk.W, pady=(15, 5))
        
        # 步骤3：Convert处理
        ttk.Label(self.main_frame, text="步骤3: COLMAP处理").grid(row=7, column=0, sticky=tk.W)
        convert_frame = ttk.Frame(self.main_frame)
        convert_frame.grid(row=7, column=1, pady=5, sticky=tk.E)
        
        self.convert_button = ttk.Button(convert_frame, text="开始COLMAP处理", command=self.convert_photos)
        self.convert_button.pack(side=tk.LEFT)
        
        self.resize_convert_var = tk.BooleanVar(value=True)
        self.resize_convert_check = ttk.Checkbutton(convert_frame, text="生成多分辨率版本", variable=self.resize_convert_var)
        self.resize_convert_check.pack(side=tk.LEFT, padx=10)
        
        # 步骤4：训练模型
        ttk.Label(self.main_frame, text="步骤4: 训练模型").grid(row=8, column=0, sticky=tk.W)
        train_frame = ttk.Frame(self.main_frame)
        train_frame.grid(row=8, column=1, pady=5, sticky=tk.E)
        
        self.train_button = ttk.Button(train_frame, text="开始训练", command=self.train_model)
        self.train_button.pack(side=tk.LEFT)
        
        ttk.Label(train_frame, text="迭代次数:").pack(side=tk.LEFT, padx=(10, 0))
        self.iterations_var = tk.StringVar(value="30000")
        self.iterations_entry = ttk.Entry(train_frame, textvariable=self.iterations_var, width=8)
        self.iterations_entry.pack(side=tk.LEFT, padx=5)
        
        # 步骤5已被移除
        
        # 进度条和状态
        ttk.Label(self.main_frame, text="进度:").grid(row=9, column=0, sticky=tk.W, pady=(15, 0))
        self.progress = ttk.Progressbar(self.main_frame, length=400, mode='determinate')
        self.progress.grid(row=9, column=1, pady=(15, 0), sticky=(tk.W, tk.E))
        
        self.status_label = ttk.Label(self.main_frame, text="就绪", foreground="green")
        self.status_label.grid(row=10, column=0, columnspan=2, pady=(5, 10), sticky=tk.W)
        
        # 输出框带滚动条
        ttk.Label(self.main_frame, text="命令输出:").grid(row=11, column=0, sticky=tk.W)
        self.output_text = scrolledtext.ScrolledText(self.main_frame, height=15, width=80, wrap=tk.WORD)
        self.output_text.grid(row=12, column=0, columnspan=2, pady=5, sticky=(tk.W, tk.E))
        
        # 底部按钮
        button_frame = ttk.Frame(self.main_frame)
        button_frame.grid(row=13, column=0, columnspan=2, pady=10)
        
        self.clear_output_button = ttk.Button(button_frame, text="清空输出", command=self.clear_output)
        self.clear_output_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(button_frame, text="停止当前任务", command=self.stop_current_task)
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        # 全局变量
        self.photo_path = None
        self.model_path = None
        self.current_process = None
        self.process_running = False
        self.output_queue = queue.Queue()
        self.progress_pattern = re.compile(r'iter (\d+)/(\d+)')
        self.start_queue_monitor()

    def start_queue_monitor(self):
        """开始监控输出队列的线程"""
        def monitor():
            while True:
                try:
                    line = self.output_queue.get(timeout=0.1)
                    self.update_output(line)
                    
                    # 更新进度条
                    match = self.progress_pattern.search(line)
                    if match:
                        current = int(match.group(1))
                        total = int(match.group(2))
                        progress = (current / total) * 100
                        self.progress["value"] = progress
                        self.update_status(f"训练进度: {current}/{total} ({progress:.1f}%)")
                        
                    self.output_queue.task_done()
                except queue.Empty:
                    self.root.update()
                    time.sleep(0.1)
                
        monitor_thread = threading.Thread(target=monitor, daemon=True)
        monitor_thread.start()

    def select_photos(self):
        """选择并设置照片文件夹"""
        folder_path = filedialog.askdirectory(title="选择包含图片的文件夹")
        if not folder_path:
            return
            
        self.photo_path = folder_path
        self.path_var.set(f"当前选择: {self.photo_path}")
        
        # 检查是否已有input文件夹
        input_path = os.path.join(self.photo_path, "input")
        if not os.path.exists(input_path):
            os.makedirs(input_path, exist_ok=True)
            
            # 检查照片并移动到input目录
            photo_count = 0
            for file in os.listdir(self.photo_path):
                if file.lower().endswith(('.png', '.jpg', '.jpeg')):
                    src = os.path.join(self.photo_path, file)
                    dst = os.path.join(input_path, file)
                    shutil.copy2(src, dst)  # 使用复制而不是移动
                    photo_count += 1
            
            if photo_count > 0:
                self.update_status(f"已复制 {photo_count} 张照片到input文件夹")
            else:
                self.update_status("警告: 未找到任何照片")
        else:
            self.update_status(f"使用现有input文件夹，包含 {len(os.listdir(input_path))} 个文件")

    def resize_photos(self):
        """缩放图片到指定尺寸"""
        if not self.photo_path:
            messagebox.showerror("错误", "请先选择照片文件夹")
            return
        
        input_path = os.path.join(self.photo_path, "input")
        if not os.path.exists(input_path) or len(os.listdir(input_path)) == 0:
            messagebox.showerror("错误", "input文件夹不存在或为空")
            return
            
        # 检查是否能执行mogrify命令
        try:
            test_cmd = "mogrify -version"
            result = subprocess.run(test_cmd, shell=True, capture_output=True, text=True)
            if result.returncode != 0:
                messagebox.showerror("错误", "无法执行mogrify命令，请确保ImageMagick已安装")
                return
        except Exception:
            messagebox.showerror("错误", "执行mogrify测试时出错，请确保ImageMagick已安装")
            return
            
        self.process_running = True
        self.progress["value"] = 0
        
        def run_resize():
            try:
                self.update_status("开始缩放图片...")
                
                # 检查图片格式
                image_files = []
                for file in os.listdir(input_path):
                    if file.lower().endswith(('.png', '.jpg', '.jpeg')):
                        image_files.append(file)
                
                if not image_files:
                    self.update_status("警告: 未找到任何图片")
                    self.process_running = False
                    return
                
                total_files = len(image_files)
                
                # 判断是否在WSL环境中
                in_wsl = os.path.exists('/proc/version') and 'Microsoft' in open('/proc/version').read()
                
                for i, file in enumerate(image_files):
                    file_path = os.path.join(input_path, file)
                    size_param = self.resize_var.get()
                    
                    # 如果已在WSL内部，不要使用wsl命令前缀
                    if self.use_wsl_var.get() and not in_wsl:
                        if not self.check_wsl_available():
                            self.update_status("错误: WSL不可用，切换到本地命令")
                            cmd = f"mogrify -resize {size_param} \"{file_path}\""
                        else:
                            # 转换Windows路径为WSL路径
                            wsl_path = self.win_to_wsl_path(file_path)
                            cmd = f"wsl mogrify -resize {size_param} '{wsl_path}'"
                    else:
                        cmd = f"mogrify -resize {size_param} \"{file_path}\""
                    
                    self.update_output(f"执行: {cmd}\n")
                    process = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    stdout, stderr = process.communicate()
                    
                    if process.returncode != 0:
                        error_msg = stderr.decode() if stderr else f"返回代码: {process.returncode}"
                        self.update_output(f"警告: 处理文件 {file} 时出错: {error_msg}\n")
                    
                    if stdout:
                        self.output_queue.put(stdout.decode())
                    if stderr:
                        self.output_queue.put(f"错误: {stderr.decode()}")
                    
                    # 更新进度
                    progress = ((i + 1) / total_files) * 100
                    self.progress["value"] = progress
                    self.update_status(f"缩放进度: {i+1}/{total_files} ({progress:.1f}%)")
                
                self.update_status(f"图片缩放完成，共处理 {total_files} 张图片")
            except Exception as e:
                self.update_status(f"缩放失败: {str(e)}")
            finally:
                self.process_running = False
        
        thread = threading.Thread(target=run_resize)
        thread.start()

    def convert_photos(self):
        """运行convert.py进行COLMAP处理"""
        if not self.photo_path:
            messagebox.showerror("错误", "请先选择照片文件夹")
            return
            
        input_path = os.path.join(self.photo_path, "input")
        if not os.path.exists(input_path) or len(os.listdir(input_path)) == 0:
            messagebox.showerror("错误", "input文件夹不存在或为空")
            return
            
        self.process_running = True
        self.progress["value"] = 0
        
        def run_convert():
            try:
                resize_flag = "--resize" if self.resize_convert_var.get() else ""
                
                # 判断是否在WSL环境中
                in_wsl = os.path.exists('/proc/version') and 'Microsoft' in open('/proc/version').read()
                
                # 如果已在WSL内部，不要使用wsl命令前缀
                if self.use_wsl_var.get() and not in_wsl:
                    if not self.check_wsl_available():
                        self.update_status("错误: WSL不可用，切换到本地命令")
                        cmd = f"python convert.py -s \"{self.photo_path}\" --no_gpu {resize_flag}"
                    else:
                        # 转换Windows路径为WSL路径
                        wsl_path = self.win_to_wsl_path(self.photo_path)
                        current_dir = self.win_to_wsl_path(os.getcwd())
                        cmd = f"wsl cd {current_dir} && python convert.py -s {wsl_path} --no_gpu {resize_flag}"
                else:
                    cmd = f"python convert.py -s \"{self.photo_path}\" --no_gpu {resize_flag}"
                
                self.update_status("开始COLMAP处理，这可能需要几分钟...")
                self.update_output(f"执行: {cmd}\n")
                
                # 创建进程并设置为类属性，以便能够停止它
                self.current_process = subprocess.Popen(
                    cmd, 
                    shell=True, 
                    stdout=subprocess.PIPE, 
                    stderr=subprocess.STDOUT,
                    universal_newlines=True,
                    bufsize=1
                )
                
                # 实时读取输出
                for line in iter(self.current_process.stdout.readline, ''):
                    if line:
                        self.output_queue.put(line)
                
                # 等待进程完成
                return_code = self.current_process.wait()
                
                if return_code == 0:
                    self.progress["value"] = 100
                    self.update_status("COLMAP处理完成")
                else:
                    self.update_status(f"COLMAP处理失败，返回代码: {return_code}")
            except Exception as e:
                self.update_status(f"COLMAP处理失败: {str(e)}")
            finally:
                self.current_process = None
                self.process_running = False
        
        thread = threading.Thread(target=run_convert)
        thread.start()

    def train_model(self):
        """训练3D Gaussian Splatting模型"""
        if not self.photo_path:
            messagebox.showerror("错误", "请先选择照片文件夹")
            return
            
        # 检查是否已完成COLMAP处理
        sparse_dir = os.path.join(self.photo_path, "sparse", "0")
        if not os.path.exists(sparse_dir):
            if not messagebox.askyesno("警告", "未检测到COLMAP处理结果，是否继续训练？"):
                return
                
        # 创建模型输出路径
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.model_path = os.path.join("output", f"model_{timestamp}")
        
        # 创建输出目录
        os.makedirs(self.model_path, exist_ok=True)
        
        # 获取迭代次数
        try:
            iterations = int(self.iterations_var.get())
        except ValueError:
            iterations = 30000  # 默认值
            
        self.process_running = True
        self.progress["value"] = 0
        
        def run_train():
            try:
                # 判断是否在WSL环境中
                in_wsl = os.path.exists('/proc/version') and 'Microsoft' in open('/proc/version').read()
                
                # 如果已在WSL内部，不要使用wsl命令前缀
                if self.use_wsl_var.get() and not in_wsl:
                    if not self.check_wsl_available():
                        self.update_status("错误: WSL不可用，切换到本地命令")
                        cmd = f"python train.py -s \"{self.photo_path}\" -m \"{self.model_path}\" --iterations {iterations}"
                    else:
                        # 转换Windows路径为WSL路径
                        wsl_source_path = self.win_to_wsl_path(self.photo_path)
                        wsl_model_path = self.win_to_wsl_path(self.model_path)
                        current_dir = self.win_to_wsl_path(os.getcwd())
                        cmd = f"wsl cd {current_dir} && python train.py -s {wsl_source_path} -m {wsl_model_path} --iterations {iterations}"
                else:
                    cmd = f"python train.py -s \"{self.photo_path}\" -m \"{self.model_path}\" --iterations {iterations}"
                
                self.update_status(f"开始训练模型，总迭代次数: {iterations}")
                self.update_output(f"执行: {cmd}\n")
                
                # 创建进程并设置为类属性，以便能够停止它
                self.current_process = subprocess.Popen(
                    cmd, 
                    shell=True, 
                    stdout=subprocess.PIPE, 
                    stderr=subprocess.STDOUT,
                    universal_newlines=True,
                    bufsize=1
                )
                
                # 实时读取输出
                for line in iter(self.current_process.stdout.readline, ''):
                    if line:
                        self.output_queue.put(line)
                
                # 等待进程完成
                return_code = self.current_process.wait()
                
                if return_code == 0:
                    self.progress["value"] = 100
                    self.update_status(f"训练完成，模型保存在: {self.model_path}")
                    # 询问是否查看结果
                    if messagebox.askyesno("训练完成", "训练已完成，是否立即查看结果？"):
                        self.view_result()
                else:
                    self.update_status(f"训练失败，返回代码: {return_code}")
            except Exception as e:
                self.update_status(f"训练失败: {str(e)}")
            finally:
                self.current_process = None
                self.process_running = False
        
        thread = threading.Thread(target=run_train)
        thread.start()

    def view_result(self):
        """打开查看器显示结果"""
        if not self.model_path or not os.path.exists(self.model_path):
            # 如果未指定模型路径，尝试查找最新的模型
            try:
                output_dir = "output"
                if os.path.exists(output_dir):
                    models = [os.path.join(output_dir, d) for d in os.listdir(output_dir) 
                             if os.path.isdir(os.path.join(output_dir, d))]
                    if models:
                        # 按修改时间排序，获取最新的模型
                        self.model_path = max(models, key=os.path.getmtime)
                    else:
                        messagebox.showerror("错误", "未找到任何模型")
                        return
                else:
                    messagebox.showerror("错误", "未找到output目录")
                    return
            except Exception as e:
                messagebox.showerror("错误", f"查找模型时出错: {str(e)}")
                return
        
        try:
            # 定义查看器选项
            vcxsrv_path = "D:\\Program Files\\VcXsrv\\xlaunch.exe"
            
            # 检查是否存在SIBR查看器应用
            viewer_path = os.path.join("SIBR_viewers", "bin", "SIBR_gaussianViewer_app.exe")
            if not os.path.exists(viewer_path):
                # 检查二进制目录
                alt_viewer_path = os.path.join("bin", "SIBR_gaussianViewer_app.exe")
                if os.path.exists(alt_viewer_path):
                    viewer_path = alt_viewer_path
                else:
                    viewer_path = None
            
            # 检查VcXsrv是否存在
            vcxsrv_exists = os.path.exists(vcxsrv_path)
            
            # 创建查看器选项窗口
            viewer_window = tk.Toplevel(self.root)
            viewer_window.title("选择查看器")
            viewer_window.geometry("400x250")
            viewer_window.transient(self.root)
            viewer_window.grab_set()
            
            ttk.Label(viewer_window, text="请选择查看结果的方式：", font=("Arial", 12)).pack(pady=(15, 20))
            
            def open_sibr_viewer():
                viewer_window.destroy()
                if not viewer_path:
                    messagebox.showerror("错误", "未找到SIBR查看器应用，请确保已编译SIBR查看器")
                    return
                
                self.update_status(f"正在打开SIBR查看器，加载模型: {self.model_path}")
                cmd = f"start \"\" \"{viewer_path}\" -m \"{self.model_path}\""
                subprocess.Popen(cmd, shell=True)
            
            def open_vcxsrv():
                viewer_window.destroy()
                if not vcxsrv_exists:
                    messagebox.showerror("错误", "未找到VcXsrv (XLaunch)，请检查路径")
                    return
                
                # 首先启动VcXsrv
                try:
                    self.update_status("正在启动VcXsrv X服务器...")
                    subprocess.Popen(f"\"{vcxsrv_path}\"", shell=True)
                    
                    # 等待X服务器启动
                    time.sleep(2)
                    
                    # 配置DISPLAY环境变量
                    display = "localhost:0.0"
                    
                    # 使用WSL启动查看器
                    if self.use_wsl_var.get():
                        wsl_model_path = self.win_to_wsl_path(self.model_path)
                        current_dir = self.win_to_wsl_path(os.getcwd())
                        
                        # WSL中使用X服务器的命令
                        cmd = f"wsl cd {current_dir} && " + \
                              f"DISPLAY={display} " + \
                              f"./bin/SIBR_gaussianViewer_app -m {wsl_model_path}"
                        
                        self.update_status(f"正在通过VcXsrv启动WSL查看器，加载模型: {self.model_path}")
                    else:
                        # 在Windows上使用X服务器
                        cmd = f"set DISPLAY={display} && " + \
                              f"bin\\SIBR_gaussianViewer_app.exe -m \"{self.model_path}\""
                        
                        self.update_status(f"正在通过VcXsrv启动查看器，加载模型: {self.model_path}")
                    
                    self.update_output(f"执行: {cmd}\n")
                    subprocess.Popen(cmd, shell=True)
                    
                except Exception as e:
                    self.update_status(f"启动VcXsrv查看器失败: {str(e)}")
            
            # SIBR查看器按钮
            sibr_frame = ttk.Frame(viewer_window, padding=10)
            sibr_frame.pack(fill=tk.X, pady=5)
            
            sibr_btn = ttk.Button(sibr_frame, text="使用SIBR本地查看器", command=open_sibr_viewer, 
                                  width=30)
            sibr_btn.pack()
            
            if not viewer_path:
                sibr_btn.state(['disabled'])
                ttk.Label(sibr_frame, text="未找到SIBR查看器", foreground="red").pack()
            
            # VcXsrv查看器按钮
            vcxsrv_frame = ttk.Frame(viewer_window, padding=10)
            vcxsrv_frame.pack(fill=tk.X, pady=5)
            
            vcxsrv_btn = ttk.Button(vcxsrv_frame, text="使用VcXsrv查看器 (WSL图形界面)", 
                                    command=open_vcxsrv, width=30)
            vcxsrv_btn.pack()
            
            if not vcxsrv_exists:
                vcxsrv_btn.state(['disabled'])
                ttk.Label(vcxsrv_frame, text="未找到VcXsrv (XLaunch)", foreground="red").pack()
            
            # 取消按钮
            ttk.Button(viewer_window, text="取消", command=viewer_window.destroy).pack(pady=10)
            
        except Exception as e:
            self.update_status(f"打开查看器失败: {str(e)}")
    
    def win_to_wsl_path(self, win_path):
        """将Windows路径转换为WSL路径"""
        if not win_path:
            return ""
        # 去除盘符前的斜杠并将盘符转为小写
        path = win_path.replace('\\', '/')
        if len(path) >= 2 and path[1] == ':':
            drive = path[0].lower()
            return f"/mnt/{drive}/{path[3:]}" if path[2] == '/' else f"/mnt/{drive}/{path[2:]}"
        return path
        
    def check_wsl_available(self):
        """检查系统是否可以使用WSL命令"""
        try:
            # 尝试执行一个简单的WSL命令
            result = subprocess.run("wsl echo test", shell=True, capture_output=True, text=True)
            return result.returncode == 0
        except Exception:
            return False
    
    def clear_output(self):
        """清空输出文本框"""
        self.output_text.delete(1.0, tk.END)
    
    def stop_current_task(self):
        """停止当前运行的任务"""
        if self.process_running and self.current_process:
            try:
                self.current_process.terminate()
                self.update_status("已停止当前任务")
                self.process_running = False
            except Exception as e:
                self.update_status(f"停止任务失败: {str(e)}")
    
    def update_status(self, message):
        """更新状态标签"""
        timestamp = datetime.datetime.now().strftime("[%H:%M:%S] ")
        self.status_label.config(text=timestamp + message)
        self.output_text.insert(tk.END, timestamp + message + "\n")
        self.output_text.see(tk.END)

    def update_output(self, message):
        """更新输出文本框"""
        self.output_text.insert(tk.END, message)
        self.output_text.see(tk.END)

if __name__ == "__main__":
    root = tk.Tk()
    app = GaussianUI(root)
    root.mainloop()
