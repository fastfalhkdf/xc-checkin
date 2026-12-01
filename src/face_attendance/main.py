import tkinter as tk
from tkinter import messagebox, simpledialog, ttk, filedialog
import cv2
import face_recognition
import numpy as np
import json
import time
import os
from database import Database
import PIL.Image
import PIL.ImageTk
import csv
import openpyxl
from tkcalendar import DateEntry
import threading

class CameraManager:
    """摄像头管理器"""
    
    def __init__(self):
        self.available_cameras = []
        self.current_camera_index = 0
        # 摄像头配置固定放在项目根目录，与运行目录无关
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.config_file = os.path.join(project_root, 'camera_config.json')
        self.load_config()
        self.detect_cameras()
    
    def load_config(self):
        """加载摄像头配置"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.current_camera_index = config.get('default_camera', 0)
        except Exception as e:
            print(f"加载摄像头配置失败：{str(e)}")
            self.current_camera_index = 0
    
    def save_config(self):
        """保存摄像头配置"""
        try:
            config = {
                'default_camera': self.current_camera_index,
                'last_updated': time.strftime('%Y-%m-%d %H:%M:%S')
            }
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存摄像头配置失败：{str(e)}")
    
    def detect_cameras(self):
        """检测可用的摄像头"""
        self.available_cameras = []
        
        # 检测最多10个摄像头设备
        for i in range(10):
            try:
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    # 尝试读取一帧来确认摄像头可用
                    ret, frame = cap.read()
                    if ret:
                        # 获取摄像头信息
                        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                        fps = int(cap.get(cv2.CAP_PROP_FPS))
                        
                        camera_info = {
                            'index': i,
                            'name': f"摄像头 {i}",
                            'resolution': f"{width}x{height}",
                            'fps': fps,
                            'description': f"摄像头 {i} ({width}x{height} @ {fps}fps)"
                        }
                        self.available_cameras.append(camera_info)
                cap.release()
            except Exception as e:
                continue
        
        # 如果没有检测到摄像头，添加默认摄像头
        if not self.available_cameras:
            self.available_cameras.append({
                'index': 0,
                'name': "默认摄像头",
                'resolution': "未知",
                'fps': 0,
                'description': "默认摄像头 (未检测到详细信息)"
            })
        
        # 验证当前选择的摄像头是否仍然可用
        current_available = any(cam['index'] == self.current_camera_index for cam in self.available_cameras)
        if not current_available and self.available_cameras:
            self.current_camera_index = self.available_cameras[0]['index']
            self.save_config()
    
    def get_camera_list(self):
        """获取摄像头列表"""
        return self.available_cameras
    
    def get_camera_descriptions(self):
        """获取摄像头描述列表"""
        return [camera['description'] for camera in self.available_cameras]
    
    def set_current_camera(self, index):
        """设置当前使用的摄像头"""
        if 0 <= index < len(self.available_cameras):
            self.current_camera_index = self.available_cameras[index]['index']
            self.save_config()
            return True
        return False
    
    def get_current_camera_index(self):
        """获取当前摄像头索引"""
        return self.current_camera_index
    
    def test_camera(self, camera_index):
        """测试指定摄像头是否可用"""
        try:
            cap = cv2.VideoCapture(camera_index)
            if cap.isOpened():
                ret, frame = cap.read()
                cap.release()
                return ret
            return False
        except:
            return False

class StudentDialog(tk.Toplevel):
    def __init__(self, parent, db, camera_manager=None):
        super().__init__(parent)
        self.db = db
        self.camera_manager = camera_manager or CameraManager()
        self.title("添加学生")
        
        # 获取屏幕尺寸并计算合适的窗口大小
        screen_width = parent.winfo_screenwidth()
        screen_height = parent.winfo_screenheight()
        
        # 计算窗口大小（屏幕的70%）
        window_width = int(screen_width * 0.7)
        window_height = int(screen_height * 0.8)
        
        # 设置最小和最大尺寸
        window_width = max(600, min(900, window_width))
        window_height = max(500, min(800, window_height))
        
        # 计算居中位置
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        
        self.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.minsize(600, 500)
        self.resizable(True, True)
        
        # 主框架
        main_frame = ttk.Frame(self)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 学生信息框架
        info_frame = ttk.LabelFrame(main_frame, text="学生信息")
        info_frame.pack(fill=tk.X, pady=(0, 20))
        
        # 使用网格布局来对齐输入框
        ttk.Label(info_frame, text="姓名:").grid(row=0, column=0, padx=10, pady=10, sticky='e')
        self.name_entry = ttk.Entry(info_frame, width=30)
        self.name_entry.grid(row=0, column=1, padx=10, pady=10)
        ttk.Label(info_frame, text="学号:").grid(row=1, column=0, padx=10, pady=10, sticky='e')
        self.student_id_entry = ttk.Entry(info_frame, width=30)
        self.student_id_entry.grid(row=1, column=1, padx=10, pady=10)
        
        # 摄像头选择框架
        camera_select_frame = ttk.LabelFrame(main_frame, text="摄像头选择")
        camera_select_frame.pack(fill=tk.X, pady=(0, 20))
        
        # 摄像头选择下拉框
        camera_frame = ttk.Frame(camera_select_frame)
        camera_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(camera_frame, text="选择摄像头:").pack(side=tk.LEFT, padx=5)
        self.camera_var = tk.StringVar()
        self.camera_combo = ttk.Combobox(camera_frame, 
                                        textvariable=self.camera_var,
                                        values=self.camera_manager.get_camera_descriptions(),
                                        width=40,
                                        state="readonly")
        self.camera_combo.pack(side=tk.LEFT, padx=5)
        
        # 设置默认摄像头
        if self.camera_manager.get_camera_descriptions():
            self.camera_combo.set(self.camera_manager.get_camera_descriptions()[0])
        
        # 刷新摄像头按钮
        ttk.Button(camera_frame, text="刷新摄像头", 
                  command=self.refresh_cameras).pack(side=tk.LEFT, padx=5)
        
        # 测试摄像头按钮
        ttk.Button(camera_frame, text="测试摄像头", 
                  command=self.test_selected_camera).pack(side=tk.LEFT, padx=5)
        
        # 绑定摄像头选择变更事件
        self.camera_combo.bind('<<ComboboxSelected>>', self.on_camera_changed)
        
        # 设置按钮样式
        style = ttk.Style()
        style.configure('Primary.TButton', font=('Arial', 11, 'bold'))
        style.configure('Camera.TButton', 
                        font=('Arial', 11, 'bold'),
                        background='#4CAF50',  # 绿色
                        foreground='white')
        
        # 添加拍照按钮到学生信息框架
        camera_icon = "📸"  # 使用 emoji 作为相机图标
        self.capture_btn = ttk.Button(
            info_frame,
            text=f"{camera_icon} 拍照采集",
            command=self.capture_photo,
            style='Camera.TButton',
            width=25
        )
        self.capture_btn.grid(row=2, column=0, columnspan=2, pady=10)
        
        # 摄像头预览框架
        camera_frame = ttk.LabelFrame(main_frame, text="摄像头预览")
        camera_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        self.camera_label = ttk.Label(camera_frame)
        self.camera_label.pack(padx=10, pady=10)
        
        # 提示信息
        ttk.Label(camera_frame, text="请确保人脸在画面中央",
                font=('Arial', 10)).pack(pady=(0, 10))
        
        # 按钮框架移到最下方
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=(10, 0))
        
        self.save_btn = ttk.Button(
            button_frame, 
            text="✓ 保存信息", 
            command=self.save_student,
            style='Primary.TButton',
            width=20,
            state=tk.DISABLED
        )
        self.save_btn.pack(side=tk.LEFT, padx=5)
        
        self.cancel_btn = ttk.Button(
            button_frame,
            text="✗ 取消",
            command=self.destroy,
            width=20
        )
        self.cancel_btn.pack(side=tk.LEFT, padx=5)
        
        # 状态标签
        self.status_label = ttk.Label(main_frame, text="", font=('Arial', 10))
        self.status_label.pack(pady=5)
        
        # 初始化摄像头
        self.cap = None
        self.captured_encoding = None
        self.init_camera()
    
    def refresh_cameras(self):
        """刷新摄像头列表"""
        self.camera_manager.detect_cameras()
        camera_descriptions = self.camera_manager.get_camera_descriptions()
        self.camera_combo['values'] = camera_descriptions
        
        if camera_descriptions:
            self.camera_combo.set(camera_descriptions[0])
            self.on_camera_changed()
        else:
            messagebox.showerror("错误", "未检测到可用摄像头")
    
    def test_selected_camera(self):
        """测试选中的摄像头"""
        selected_index = self.camera_combo.current()
        if selected_index >= 0:
            camera_info = self.camera_manager.get_camera_list()[selected_index]
            camera_index = camera_info['index']
            
            if self.camera_manager.test_camera(camera_index):
                messagebox.showinfo("测试结果", f"摄像头 {camera_index} 工作正常")
            else:
                messagebox.showerror("测试结果", f"摄像头 {camera_index} 无法正常工作")
        else:
            messagebox.showwarning("警告", "请先选择一个摄像头")
    
    def on_camera_changed(self, event=None):
        """摄像头选择变更时的处理"""
        selected_index = self.camera_combo.current()
        if selected_index >= 0:
            self.camera_manager.set_current_camera(selected_index)
            self.restart_camera()
    
    def init_camera(self):
        """初始化摄像头"""
        try:
            camera_index = self.camera_manager.get_current_camera_index()
            self.cap = cv2.VideoCapture(camera_index)
            if not self.cap.isOpened():
                raise ValueError(f"无法打开摄像头 {camera_index}")
            self.update_camera()
        except Exception as e:
            messagebox.showerror("错误", f"摄像头初始化失败：{str(e)}")
    
    def restart_camera(self):
        """重启摄像头"""
        if self.cap and self.cap.isOpened():
            self.cap.release()
        
        try:
            camera_index = self.camera_manager.get_current_camera_index()
            self.cap = cv2.VideoCapture(camera_index)
            if not self.cap.isOpened():
                raise ValueError(f"无法打开摄像头 {camera_index}")
            
            # 重置拍照状态
            self.captured_encoding = None
            self.save_btn.configure(state=tk.DISABLED)
            self.capture_btn.configure(state=tk.NORMAL)
            
        except Exception as e:
            messagebox.showerror("错误", f"摄像头切换失败：{str(e)}")
    
    def update_camera(self):
        # 读取摄像头画面
        ret, frame = self.cap.read()
        if ret:
            # 转换颜色空间从BGR到RGB
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            # 调整图像大小以适应显示
            frame_rgb = cv2.resize(frame_rgb, (640, 480))
            
            # 在预览画面中添加人脸框
            face_locations = face_recognition.face_locations(frame_rgb)
            for top, right, bottom, left in face_locations:
                # 画出人脸框
                cv2.rectangle(frame_rgb, (left, top), (right, bottom), (0, 255, 0), 2)
            
            # 转换为PhotoImage
            photo = PIL.ImageTk.PhotoImage(image=PIL.Image.fromarray(frame_rgb))
            self.camera_label.configure(image=photo)
            self.camera_label.image = photo
            
            # 更新状态标签
            if len(face_locations) == 0:
                self.status_label.config(text="未检测到人脸", foreground="red")
            elif len(face_locations) > 1:
                self.status_label.config(text="检测到多个人脸，请确保画面中只有一个人脸", foreground="red")
            else:
                self.status_label.config(text="检测到人脸，可以进行拍照", foreground="green")
            
            # 如果没有拍照，则继续更新摄像头画面
            if not self.captured_encoding:
                self.after(10, self.update_camera)
    
    def capture_photo(self):
        # 读取摄像头中的一帧图像
        ret, frame = self.cap.read()
        if ret:
            # 检测人脸
            face_locations = face_recognition.face_locations(frame)
            if not face_locations:
                # 如果未检测到人脸，则显示错误消息并返回
                messagebox.showerror("错误", "未检测到人脸，请重试")
                return
                
            if len(face_locations) > 1:
                # 如果检测到多个人脸，则显示错误消息并返回
                messagebox.showerror("错误", "检测到多个人脸，请确保画面中只有一个人脸")
                return
                
            # 获取人脸区域
            top, right, bottom, left = face_locations[0]
            face_image = frame[top:bottom, left:right]
            
            # 检查人脸大小是否合适
            face_height, face_width = face_image.shape[:2]
            min_face_size = 100  # 最小人脸尺寸
            if face_height < min_face_size or face_width < min_face_size:
                messagebox.showerror("错误", "人脸太小，请靠近摄像头")
                return
                
            # 检查人脸是否在画面中央
            frame_height, frame_width = frame.shape[:2]
            center_x = (left + right) / 2
            center_y = (top + bottom) / 2
            center_threshold = 0.2  # 允许的偏离中心范围
            
            if (abs(center_x - frame_width/2) > frame_width * center_threshold or
                abs(center_y - frame_height/2) > frame_height * center_threshold):
                messagebox.showerror("错误", "请将人脸放在画面中央")
                return
                
            # 检查人脸角度
            face_landmarks = face_recognition.face_landmarks(frame, face_locations)
            if face_landmarks:
                landmarks = face_landmarks[0]
                # 检查眼睛是否水平
                left_eye = landmarks['left_eye']
                right_eye = landmarks['right_eye']
                left_eye_y = sum(point[1] for point in left_eye) / len(left_eye)
                right_eye_y = sum(point[1] for point in right_eye) / len(right_eye)
                
                if abs(left_eye_y - right_eye_y) > 5:  # 允许5像素的误差
                    messagebox.showerror("错误", "请保持头部水平")
                    return
                
                # 检查人脸是否正对摄像头
                nose = landmarks['nose_bridge']
                nose_tip = landmarks['nose_tip']
                nose_center = sum(point[0] for point in nose_tip) / len(nose_tip)
                face_center = (left + right) / 2
                
                if abs(nose_center - face_center) > 10:  # 允许10像素的误差
                    messagebox.showerror("错误", "请正对摄像头")
                    return
            
            # 获取人脸编码
            face_encodings = face_recognition.face_encodings(frame, face_locations)
            self.captured_encoding = face_encodings[0]
            
            # 显示成功消息并启用保存按钮
            messagebox.showinfo("成功", "人脸采集成功！")
            self.save_btn.configure(state=tk.NORMAL)
            self.capture_btn.configure(state=tk.DISABLED)
            
            # 停止摄像头预览
            self.cap.release()
    
    def save_student(self):
        # 获取输入框中的姓名和学号
        name = self.name_entry.get().strip()
        student_id = self.student_id_entry.get().strip()
        
        # 如果姓名和学号为空，则弹出错误提示框
        if not name or not student_id:
            messagebox.showerror("错误", "姓名和学号不能为空")
            return
            
        # 尝试将学生信息添加到数据库中
        try:
            self.db.add_student(name, student_id, self.captured_encoding)
            # 添加成功后，弹出成功提示框
            messagebox.showinfo("成功", "学生信息添加成功！")
            # 关闭当前窗口
            self.destroy()
        # 如果添加失败，则弹出错误提示框
        except ValueError as e:
            messagebox.showerror("错误", str(e))
    
    def destroy(self):
        # 如果摄像头已经打开，则释放摄像头资源
        if self.cap.isOpened():
            self.cap.release()
        # 调用父类的destroy方法
        super().destroy()

class StudentListDialog(tk.Toplevel):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.title("学生列表")
        
        # 获取屏幕尺寸并计算合适的窗口大小
        screen_width = parent.winfo_screenwidth()
        screen_height = parent.winfo_screenheight()
        
        # 计算窗口大小（屏幕的60%）
        window_width = int(screen_width * 0.6)
        window_height = int(screen_height * 0.6)
        
        # 设置最小和最大尺寸
        window_width = max(500, min(800, window_width))
        window_height = max(400, min(600, window_height))
        
        # 计算居中位置
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        
        self.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.minsize(500, 400)
        self.resizable(True, True)
        
        # 保存数据库引用
        self.db = db
        
        # 主框架
        main_frame = ttk.Frame(self)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 搜索框架
        search_frame = ttk.Frame(main_frame)
        search_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(search_frame, text="搜索:").pack(side=tk.LEFT, padx=5)
        self.search_var = tk.StringVar()
        self.search_var.trace('w', self.filter_students)
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        
        # 创建表格
        columns = ('姓名', '学号')
        self.tree = ttk.Treeview(main_frame, columns=columns, show='headings')
        
        # 设置列标题
        for col in columns:
            self.tree.heading(col, text=col, command=lambda c=col: self.sort_students(c))
            self.tree.column(col, width=150)
        
        # 绑定双击事件
        self.tree.bind('<Double-1>', self.on_double_click)
        
        # 绑定右键菜单
        self.tree.bind('<Button-3>', self.show_context_menu)
        
        # 创建右键菜单
        self.context_menu = tk.Menu(self, tearoff=0)
        self.context_menu.add_command(label="删除学生", command=self.delete_student)
        self.context_menu.add_separator()
        self.context_menu.add_command(label="查看详情", command=self.show_student_details)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(main_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        # 放置表格和滚动条
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 底部按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(button_frame, text="刷新", command=self.refresh_list).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="删除学生", command=self.delete_student).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="关闭", command=self.destroy).pack(side=tk.RIGHT, padx=5)
        
        # 加载学生数据
        self.all_students = []
        self.refresh_list()
        
    def refresh_list(self):
        print("[DEBUG] 刷新学生列表开始")
        
        # 清空表格
        for item in self.tree.get_children():
            self.tree.delete(item)
        print("[DEBUG] 表格已清空")
            
        # 获取所有学生
        self.all_students = self.db.get_all_students()
        print(f"[DEBUG] 从数据库获取到 {len(self.all_students)} 个学生")
        
        # 显示学生
        for student in self.all_students:
            self.tree.insert('', tk.END, values=(student['name'], student['student_id']))
        
        print(f"[DEBUG] 学生列表刷新完成，显示了 {len(self.all_students)} 个学生")
    
    def filter_students(self, *args):
        # 清空表格
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        search_text = self.search_var.get().lower()
        
        # 过滤并显示学生
        for student in self.all_students:
            if (search_text in student['name'].lower() or 
                search_text in student['student_id'].lower()):
                self.tree.insert('', tk.END, values=(student['name'], student['student_id']))
    
    def sort_students(self, column):
        # 获取所有项目
        items = [(self.tree.set(item, column), item) for item in self.tree.get_children('')]
        
        # 排序
        items.sort()
        
        # 重新插入排序后的项目
        for index, (_, item) in enumerate(items):
            self.tree.move(item, '', index)
    
    def delete_student(self):
        """删除选中的学生"""
        print("[DEBUG] 删除学生方法被调用")
        
        # 获取选中的项目
        selected_items = self.tree.selection()
        
        if not selected_items:
            messagebox.showwarning("警告", "请先选择要删除的学生")
            return
        
        # 获取选中学生的信息
        selected_item = selected_items[0]
        values = self.tree.item(selected_item)['values']
        student_name = values[0]
        student_id = values[1]
        
        print(f"[DEBUG] 选中的学生: {student_name} ({student_id})")
        print(f"[DEBUG] 学号类型: {type(student_id)}")
        print(f"[DEBUG] 学号长度: {len(str(student_id))}")
        print(f"[DEBUG] 学号repr: {repr(student_id)}")
        
        # 确保学号是字符串并去除空格
        student_id = str(student_id).strip()
        print(f"[DEBUG] 标准化后的学号: '{student_id}'")
        
        # 确认删除
        result = messagebox.askyesno(
            "确认删除", 
            f"确定要删除学生 {student_name} (学号: {student_id}) 吗？\n\n"
            "注意：删除学生将同时删除该学生的所有考勤记录，此操作不可撤销！",
            icon='warning'
        )
        
        if result:
            try:
                print(f"[DEBUG] 用户确认删除，开始执行删除操作")
                
                # 执行删除操作
                success = self.db.delete_student(student_id)
                
                print(f"[DEBUG] 删除操作结果: {success}")
                
                if success:
                    messagebox.showinfo("成功", f"学生 {student_name} 已成功删除")
                    # 刷新列表
                    print(f"[DEBUG] 开始刷新学生列表")
                    self.refresh_list()
                    print(f"[DEBUG] 学生列表刷新完成")
                else:
                    messagebox.showerror("错误", "删除失败：学生不存在")
                    
            except Exception as e:
                print(f"[DEBUG] 删除过程中发生异常: {str(e)}")
                import traceback
                traceback.print_exc()
                messagebox.showerror("错误", f"删除学生时发生错误：{str(e)}")
        else:
            print(f"[DEBUG] 用户取消删除操作")
    
    def get_selected_student(self):
        """获取选中的学生信息"""
        selected_items = self.tree.selection()
        if not selected_items:
            return None
        
        selected_item = selected_items[0]
        values = self.tree.item(selected_item)['values']
        return {
            'name': values[0],
            'student_id': values[1]
        }
    
    def on_double_click(self, event):
        """双击事件处理"""
        selected_student = self.get_selected_student()
        if selected_student:
            self.show_student_details()
    
    def show_context_menu(self, event):
        """显示右键菜单"""
        # 选中右键点击的项目
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)
    
    def show_student_details(self):
        """显示学生详细信息"""
        selected_student = self.get_selected_student()
        if not selected_student:
            messagebox.showwarning("警告", "请先选择一个学生")
            return
        
        # 获取学生的考勤记录
        attendance_records = self.db.get_attendance_records()
        student_records = [r for r in attendance_records if r['student_id'] == selected_student['student_id']]
        
        # 创建详情对话框
        details_dialog = StudentDetailsDialog(self, selected_student, student_records)
        details_dialog.grab_set()

class StudentDetailsDialog(tk.Toplevel):
    """学生详情对话框"""
    
    def __init__(self, parent, student_info, attendance_records):
        super().__init__(parent)
        self.title(f"学生详情 - {student_info['name']}")
        self.student_info = student_info
        self.attendance_records = attendance_records
        
        # 设置窗口大小和位置
        self.geometry("600x500")
        self.minsize(500, 400)
        self.resizable(True, True)
        
        # 居中显示
        self.transient(parent)
        self.grab_set()
        
        # 创建界面
        self.create_widgets()
        
        # 加载数据
        self.load_data()
    
    def create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 学生基本信息
        info_frame = ttk.LabelFrame(main_frame, text="基本信息", padding="10")
        info_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(info_frame, text="姓名:", font=('Microsoft YaHei UI', 10, 'bold')).grid(row=0, column=0, sticky='w', padx=5, pady=5)
        ttk.Label(info_frame, text=self.student_info['name'], font=('Microsoft YaHei UI', 10)).grid(row=0, column=1, sticky='w', padx=5, pady=5)
        
        ttk.Label(info_frame, text="学号:", font=('Microsoft YaHei UI', 10, 'bold')).grid(row=1, column=0, sticky='w', padx=5, pady=5)
        ttk.Label(info_frame, text=self.student_info['student_id'], font=('Microsoft YaHei UI', 10)).grid(row=1, column=1, sticky='w', padx=5, pady=5)
        
        # 考勤统计
        stats_frame = ttk.LabelFrame(main_frame, text="考勤统计", padding="10")
        stats_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.total_label = ttk.Label(stats_frame, text="总签到次数: 0", font=('Microsoft YaHei UI', 10))
        self.total_label.grid(row=0, column=0, sticky='w', padx=5, pady=2)
        
        self.present_label = ttk.Label(stats_frame, text="正常签到: 0", font=('Microsoft YaHei UI', 10))
        self.present_label.grid(row=0, column=1, sticky='w', padx=5, pady=2)
        
        self.late_label = ttk.Label(stats_frame, text="迟到次数: 0", font=('Microsoft YaHei UI', 10))
        self.late_label.grid(row=1, column=0, sticky='w', padx=5, pady=2)
        
        self.rate_label = ttk.Label(stats_frame, text="出勤率: 0%", font=('Microsoft YaHei UI', 10))
        self.rate_label.grid(row=1, column=1, sticky='w', padx=5, pady=2)
        
        # 考勤记录列表
        records_frame = ttk.LabelFrame(main_frame, text="考勤记录", padding="10")
        records_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 创建表格
        columns = ('日期', '课程', '时间', '状态')
        self.records_tree = ttk.Treeview(records_frame, columns=columns, show='headings', height=10)
        
        # 设置列标题和宽度
        self.records_tree.heading('日期', text='日期')
        self.records_tree.heading('课程', text='课程')
        self.records_tree.heading('时间', text='签到时间')
        self.records_tree.heading('状态', text='状态')
        
        self.records_tree.column('日期', width=100)
        self.records_tree.column('课程', width=120)
        self.records_tree.column('时间', width=80)
        self.records_tree.column('状态', width=80)
        
        # 添加滚动条
        records_scrollbar = ttk.Scrollbar(records_frame, orient=tk.VERTICAL, command=self.records_tree.yview)
        self.records_tree.configure(yscrollcommand=records_scrollbar.set)
        
        # 放置表格和滚动条
        self.records_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        records_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="关闭", command=self.destroy).pack(side=tk.RIGHT, padx=5)
    
    def load_data(self):
        """加载学生数据"""
        # 统计考勤数据
        total_records = len(self.attendance_records)
        present_count = len([r for r in self.attendance_records if r['status'] == '已到'])
        late_count = len([r for r in self.attendance_records if r['status'] == '迟到'])
        
        # 更新统计标签
        self.total_label.config(text=f"总签到次数: {total_records}")
        self.present_label.config(text=f"正常签到: {present_count}")
        self.late_label.config(text=f"迟到次数: {late_count}")
        
        # 计算出勤率（这里简化为签到次数，实际应该考虑总课程数）
        if total_records > 0:
            rate = ((present_count + late_count) / total_records) * 100
            self.rate_label.config(text=f"签到率: {rate:.1f}%")
        
        # 加载考勤记录到表格
        for record in sorted(self.attendance_records, key=lambda x: x['timestamp'], reverse=True):
            date = record['timestamp'].split()[0]
            time_part = record['timestamp'].split()[1]
            
            self.records_tree.insert('', tk.END, values=(
                date,
                record['course'],
                time_part,
                record['status']
            ))

class CourseDialog(tk.Toplevel):
    def __init__(self, parent, db):
        super().__init__(parent)
        self.title("课程管理")
        self.db = db
        
        # 获取屏幕尺寸并计算合适的窗口大小
        screen_width = parent.winfo_screenwidth()
        screen_height = parent.winfo_screenheight()
        
        # 计算窗口大小（屏幕的80%）
        window_width = int(screen_width * 0.8)
        window_height = int(screen_height * 0.8)
        
        # 设置最小和最大尺寸
        window_width = max(700, min(1000, window_width))
        window_height = max(500, min(800, window_height))
        
        # 计算居中位置
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        
        self.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.minsize(700, 500)
        self.resizable(True, True)
        
        # 创建主框架
        main_frame = ttk.Frame(self, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建左右分栏
        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        right_frame = ttk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # 添加课程列表
        list_frame = ttk.LabelFrame(left_frame, text="课程列表")
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        # 创建课程列表
        self.course_list = ttk.Treeview(list_frame, 
                                        columns=('name'),
                                        show='headings',
                                        height=15)
        
        # 设置列标题
        self.course_list.heading('name', text='课程名称')
        
        # 设置列宽
        self.course_list.column('name', width=200)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.course_list.yview)
        self.course_list.configure(yscrollcommand=scrollbar.set)
        
        self.course_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建按钮框架
        button_frame = ttk.Frame(left_frame)
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="添加课程", 
                    command=self.add_course).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="修改时间", 
                    command=self.edit_schedule).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="删除课程", 
                    command=self.delete_course).pack(side=tk.LEFT, padx=5)
        
        # 创建时间表显示框
        schedule_frame = ttk.LabelFrame(right_frame, text="时间表")
        schedule_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建时间表文本显示框
        self.schedule_text = tk.Text(schedule_frame, wrap=tk.WORD, height=20, width=40)
        self.schedule_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 设置文本只读
        self.schedule_text.config(state=tk.DISABLED)
        
        # 绑定选择事件
        self.course_list.bind('<<TreeviewSelect>>', self.on_course_select)
        
        # 刷新课程列表
        self.refresh_course_list()
    
    def on_course_select(self, event):
        """处理课程选择事件"""
        selected = self.course_list.selection()
        if not selected:
            return
            
        course_name = self.course_list.item(selected[0])['values'][0]
        
        # 获取课程信息
        course = next((c for c in self.db.get_all_courses() if c['name'] == course_name), None)
        if not course:
            return
            
        # 清空并更新时间表显示
        self.schedule_text.config(state=tk.NORMAL)
        self.schedule_text.delete(1.0, tk.END)
        
        # 格式化时间表显示
        weekday_names = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
        
        # 将时间表转换为可排序的格式
        time_slots = []
        for slot in course['schedule']:
            # 将时间转换为分钟数以便排序
            start_hour, start_minute = map(int, slot['start_time'].split(':'))
            start_minutes = start_hour * 60 + start_minute
            
            time_slots.append({
                'weekday': slot['weekday'],
                'start_time': slot['start_time'],
                'end_time': slot['end_time'],
                'start_minutes': start_minutes
            })
        
        # 按星期和时间排序
        time_slots.sort(key=lambda x: (x['weekday'], x['start_minutes']))
        
        # 显示排序后的时间表
        for slot in time_slots:
            self.schedule_text.insert(tk.END, 
                f"{weekday_names[slot['weekday']-1]} {slot['start_time']}-{slot['end_time']}\n")
        
        # 设置文本只读
        self.schedule_text.config(state=tk.DISABLED)
    
    def refresh_course_list(self):
        """刷新课程列表"""
        # 清空列表
        for item in self.course_list.get_children():
            self.course_list.delete(item)
        
        # 重新加载课程
        courses = self.db.get_all_courses()
        for course in courses:
            self.course_list.insert('', tk.END, values=(course['name'],))
    
    def edit_schedule(self):
        """修改课程时间"""
        selected = self.course_list.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择要修改的课程")
            return
        
        course_name = self.course_list.item(selected[0])['values'][0]
        
        # 创建修改时间对话框
        dialog = tk.Toplevel(self)
        dialog.title(f"修改课程时间 - {course_name}")
        dialog.geometry("600x500")
        
        # 获取当前课程信息
        course_info = next((c for c in self.db.get_all_courses() if c['name'] == course_name), None)
        if not course_info:
            messagebox.showerror("错误", "课程不存在")
            dialog.destroy()
            return
        
        current_schedule = course_info['schedule']
        
        # 创建主框架
        main_frame = ttk.Frame(dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 添加说明标签
        ttk.Label(main_frame, 
                text="请修改课程时间表\n格式：星期(1-7) 开始时间(HH:MM) 结束时间(HH:MM)",
                font=('Microsoft YaHei UI', 10)).pack(pady=(0, 20))
        
        # 创建时间表框架
        schedule_frame = ttk.LabelFrame(main_frame, text="时间表")
        schedule_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        # 创建时间表列表
        schedule_list = ttk.Treeview(schedule_frame, 
                                    columns=('weekday', 'start_time', 'end_time'),
                                    show='headings',
                                    height=10)
        
        # 设置列标题
        schedule_list.heading('weekday', text='星期')
        schedule_list.heading('start_time', text='开始时间')
        schedule_list.heading('end_time', text='结束时间')
        
        # 设置列宽
        schedule_list.column('weekday', width=100)
        schedule_list.column('start_time', width=150)
        schedule_list.column('end_time', width=150)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(schedule_frame, orient=tk.VERTICAL, command=schedule_list.yview)
        schedule_list.configure(yscrollcommand=scrollbar.set)
        
        schedule_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 添加现有时间表
        weekday_names = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
        for slot in current_schedule:
            schedule_list.insert('', tk.END, values=(
                weekday_names[slot['weekday']-1],
                slot['start_time'],
                slot['end_time']
            ))
        
        # 创建编辑框架
        edit_frame = ttk.LabelFrame(main_frame, text="编辑时间")
        edit_frame.pack(fill=tk.X, pady=(0, 20))
        
        # 星期选择
        weekday_frame = ttk.Frame(edit_frame)
        weekday_frame.pack(fill=tk.X, pady=5)
        ttk.Label(weekday_frame, text="星期:").pack(side=tk.LEFT, padx=5)
        weekday_var = tk.StringVar()
        weekday_combo = ttk.Combobox(weekday_frame, 
                                    textvariable=weekday_var,
                                    values=['周一', '周二', '周三', '周四', '周五', '周六', '周日'],
                                    width=10)
        weekday_combo.pack(side=tk.LEFT, padx=5)
        
        # 开始时间
        start_frame = ttk.Frame(edit_frame)
        start_frame.pack(fill=tk.X, pady=5)
        ttk.Label(start_frame, text="开始时间:").pack(side=tk.LEFT, padx=5)
        start_time_var = tk.StringVar()
        ttk.Entry(start_frame, textvariable=start_time_var, width=10).pack(side=tk.LEFT, padx=5)
        ttk.Label(start_frame, text="(HH:MM)").pack(side=tk.LEFT)
        
        # 结束时间
        end_frame = ttk.Frame(edit_frame)
        end_frame.pack(fill=tk.X, pady=5)
        ttk.Label(end_frame, text="结束时间:").pack(side=tk.LEFT, padx=5)
        end_time_var = tk.StringVar()
        ttk.Entry(end_frame, textvariable=end_time_var, width=10).pack(side=tk.LEFT, padx=5)
        ttk.Label(end_frame, text="(HH:MM)").pack(side=tk.LEFT)
        
        def add_time_slot():
            """添加时间表项"""
            try:
                # 获取输入值
                weekday = weekday_var.get()
                start_time = start_time_var.get()
                end_time = end_time_var.get()
                
                # 验证输入
                if not all([weekday, start_time, end_time]):
                    messagebox.showerror("错误", "请填写所有字段")
                    return
                
                # 验证时间格式
                try:
                    time.strptime(start_time, '%H:%M')
                    time.strptime(end_time, '%H:%M')
                except ValueError:
                    messagebox.showerror("错误", "时间格式必须为 HH:MM")
                    return
                
                # 添加到列表
                schedule_list.insert('', tk.END, values=(weekday, start_time, end_time))
                
                # 清空输入框
                weekday_var.set('')
                start_time_var.set('')
                end_time_var.set('')
                
            except Exception as e:
                messagebox.showerror("错误", str(e))
        
        def delete_time_slot():
            """删除选中的时间表项"""
            selected = schedule_list.selection()
            if not selected:
                messagebox.showwarning("警告", "请先选择要删除的时间")
                return
            
            if messagebox.askyesno("确认", "确定要删除选中的时间吗？"):
                for item in selected:
                    schedule_list.delete(item)
        
        def save_schedule():
            """保存时间表"""
            try:
                # 获取所有时间表项
                schedule = []
                for item in schedule_list.get_children():
                    values = schedule_list.item(item)['values']
                    weekday_names = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
                    weekday = weekday_names.index(values[0]) + 1
                    
                    schedule.append({
                        'weekday': weekday,
                        'start_time': values[1],
                        'end_time': values[2]
                    })
                
                # 保存到数据库
                self.db.update_course_schedule(course_name, schedule)
                
                messagebox.showinfo("成功", "课程时间表已更新")
                dialog.destroy()
                self.refresh_course_list()
                
            except Exception as e:
                messagebox.showerror("错误", str(e))
        
        # 按钮框架
        button_frame = ttk.Frame(edit_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(button_frame, text="添加时间", 
                    command=add_time_slot).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="删除选中", 
                    command=delete_time_slot).pack(side=tk.LEFT, padx=5)
        
        # 底部按钮
        bottom_frame = ttk.Frame(main_frame)
        bottom_frame.pack(fill=tk.X)
        
        ttk.Button(bottom_frame, text="保存", 
                    command=save_schedule).pack(side=tk.RIGHT, padx=5)
        ttk.Button(bottom_frame, text="取消", 
                    command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
        
        # 设置对话框为模态窗口
        dialog.grab_set()
        self.wait_window(dialog)
    
    def add_course(self):
        """添加新课程"""
        # 创建添加课程对话框
        dialog = tk.Toplevel(self)
        dialog.title("添加新课程")
        dialog.geometry("600x500")
        
        # 创建主框架
        main_frame = ttk.Frame(dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 添加说明标签
        ttk.Label(main_frame, 
                text="请填写课程信息\n时间格式：星期(1-7) 开始时间(HH:MM) 结束时间(HH:MM)",
                font=('Microsoft YaHei UI', 10)).pack(pady=(0, 20))
        
        # 课程名称输入
        name_frame = ttk.Frame(main_frame)
        name_frame.pack(fill=tk.X, pady=(0, 20))
        ttk.Label(name_frame, text="课程名称:").pack(side=tk.LEFT, padx=5)
        name_var = tk.StringVar()
        ttk.Entry(name_frame, textvariable=name_var, width=30).pack(side=tk.LEFT, padx=5)
        
        # 创建时间表框架
        schedule_frame = ttk.LabelFrame(main_frame, text="时间表")
        schedule_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        # 创建时间表列表
        schedule_list = ttk.Treeview(schedule_frame, 
                                    columns=('weekday', 'start_time', 'end_time'),
                                    show='headings',
                                    height=10)
        
        # 设置列标题
        schedule_list.heading('weekday', text='星期')
        schedule_list.heading('start_time', text='开始时间')
        schedule_list.heading('end_time', text='结束时间')
        
        # 设置列宽
        schedule_list.column('weekday', width=100)
        schedule_list.column('start_time', width=150)
        schedule_list.column('end_time', width=150)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(schedule_frame, orient=tk.VERTICAL, command=schedule_list.yview)
        schedule_list.configure(yscrollcommand=scrollbar.set)
        
        schedule_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建编辑框架
        edit_frame = ttk.LabelFrame(main_frame, text="编辑时间")
        edit_frame.pack(fill=tk.X, pady=(0, 20))
        
        # 星期选择
        weekday_frame = ttk.Frame(edit_frame)
        weekday_frame.pack(fill=tk.X, pady=5)
        ttk.Label(weekday_frame, text="星期:").pack(side=tk.LEFT, padx=5)
        weekday_var = tk.StringVar()
        weekday_combo = ttk.Combobox(weekday_frame, 
                                    textvariable=weekday_var,
                                    values=['周一', '周二', '周三', '周四', '周五', '周六', '周日'],
                                    width=10)
        weekday_combo.pack(side=tk.LEFT, padx=5)
        
        # 开始时间
        start_frame = ttk.Frame(edit_frame)
        start_frame.pack(fill=tk.X, pady=5)
        ttk.Label(start_frame, text="开始时间:").pack(side=tk.LEFT, padx=5)
        start_time_var = tk.StringVar()
        ttk.Entry(start_frame, textvariable=start_time_var, width=10).pack(side=tk.LEFT, padx=5)
        ttk.Label(start_frame, text="(HH:MM)").pack(side=tk.LEFT)
        
        # 结束时间
        end_frame = ttk.Frame(edit_frame)
        end_frame.pack(fill=tk.X, pady=5)
        ttk.Label(end_frame, text="结束时间:").pack(side=tk.LEFT, padx=5)
        end_time_var = tk.StringVar()
        ttk.Entry(end_frame, textvariable=end_time_var, width=10).pack(side=tk.LEFT, padx=5)
        ttk.Label(end_frame, text="(HH:MM)").pack(side=tk.LEFT)
        
        def add_time_slot():
            """添加时间表项"""
            try:
                # 获取输入值
                weekday = weekday_var.get()
                start_time = start_time_var.get()
                end_time = end_time_var.get()
                
                # 验证输入
                if not all([weekday, start_time, end_time]):
                    messagebox.showerror("错误", "请填写所有字段")
                    return
                
                # 验证时间格式
                try:
                    time.strptime(start_time, '%H:%M')
                    time.strptime(end_time, '%H:%M')
                except ValueError:
                    messagebox.showerror("错误", "时间格式必须为 HH:MM")
                    return
                
                # 添加到列表
                schedule_list.insert('', tk.END, values=(weekday, start_time, end_time))
                
                # 清空输入框
                weekday_var.set('')
                start_time_var.set('')
                end_time_var.set('')
                
            except Exception as e:
                messagebox.showerror("错误", str(e))
        
        def delete_time_slot():
            """删除选中的时间表项"""
            selected = schedule_list.selection()
            if not selected:
                messagebox.showwarning("警告", "请先选择要删除的时间")
                return
            
            if messagebox.askyesno("确认", "确定要删除选中的时间吗？"):
                for item in selected:
                    schedule_list.delete(item)
        
        def save_course():
            """保存课程"""
            try:
                # 获取课程名称
                course_name = name_var.get().strip()
                if not course_name:
                    messagebox.showerror("错误", "请输入课程名称")
                    return
                
                # 获取时间表
                schedule = []
                for item in schedule_list.get_children():
                    values = schedule_list.item(item)['values']
                    weekday_names = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
                    weekday = weekday_names.index(values[0]) + 1
                    
                    schedule.append({
                        'weekday': weekday,
                        'start_time': values[1],
                        'end_time': values[2]
                    })
                
                if not schedule:
                    messagebox.showerror("错误", "请至少添加一个上课时间")
                    return
                
                # 保存到数据库
                self.db.add_course(course_name, schedule)
                
                messagebox.showinfo("成功", "课程添加成功")
                dialog.destroy()
                self.refresh_course_list()
                
            except Exception as e:
                messagebox.showerror("错误", str(e))
        
        # 按钮框架
        button_frame = ttk.Frame(edit_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        ttk.Button(button_frame, text="添加时间", 
                    command=add_time_slot).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="删除选中", 
                    command=delete_time_slot).pack(side=tk.LEFT, padx=5)
        
        # 底部按钮
        bottom_frame = ttk.Frame(main_frame)
        bottom_frame.pack(fill=tk.X)
        
        ttk.Button(bottom_frame, text="保存", 
                    command=save_course).pack(side=tk.RIGHT, padx=5)
        ttk.Button(bottom_frame, text="取消", 
                    command=dialog.destroy).pack(side=tk.RIGHT, padx=5)
        
        # 设置对话框为模态窗口
        dialog.grab_set()
        self.wait_window(dialog)
    
    def delete_course(self):
        """删除课程"""
        selected = self.course_list.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择要删除的课程")
            return
        
        course_name = self.course_list.item(selected[0])['values'][0]
        
        if messagebox.askyesno("确认", f"确定要删除课程 {course_name} 吗？"):
            try:
                self.db.delete_course(course_name)
                messagebox.showinfo("成功", "课程已删除")
                self.refresh_course_list()
            except Exception as e:
                messagebox.showerror("错误", str(e))
    
    def create_attendance_tab(self, title, records):
        """创建考勤记录标签页"""
        # 添加调试信息
        print(f"创建标签页: {title}")
        print(f"记录数据: {records}")
        
        # 创建标签页框架
        tab = ttk.Frame(self.notebook, padding="10")
        
        # 创建统计信息框架
        stats_frame = ttk.LabelFrame(tab, text="考勤统计")
        stats_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 创建统计信息网格
        stats_grid = ttk.Frame(stats_frame)
        stats_grid.pack(fill=tk.X, padx=10, pady=10)
        
        # 计算统计数据
        total_students = sum(len(records.get(status, [])) for status in ['已到', '迟到', '未到'])
        present_count = len(records.get('已到', []))
        late_count = len(records.get('迟到', []))
        not_present_count = len(records.get('未到', []))
        attendance_rate = (present_count + late_count) / total_students * 100 if total_students > 0 else 0
        
        # 添加调试信息
        print(f"未到人数: {not_present_count}")
        print(f"未到记录: {records.get('未到', [])}")
        
        # 创建统计信息标签
        stats = [
            ("总人数", total_students),
            ("已到", present_count),
            ("迟到", late_count),
            ("未到", not_present_count),
            ("出勤率", f"{attendance_rate:.1f}%")
        ]
        
        for i, (label, value) in enumerate(stats):
            row = i // 3
            col = i % 3
            frame = ttk.Frame(stats_grid)
            frame.grid(row=row, column=col, padx=10, pady=5, sticky='w')
            
            ttk.Label(frame, text=f"{label}:", font=('Microsoft YaHei UI', 10)).pack(side=tk.LEFT)
            ttk.Label(frame, text=str(value), font=('Microsoft YaHei UI', 10, 'bold')).pack(side=tk.LEFT, padx=5)
        
        # 创建记录显示框架
        records_frame = ttk.LabelFrame(tab, text="考勤记录")
        records_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 创建画布和滚动条
        canvas = tk.Canvas(records_frame)
        scrollbar = ttk.Scrollbar(records_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        # 配置画布
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # 放置画布和滚动条
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 创建三个子框架用于显示不同状态的考勤记录
        status_frames = {}
        for status, label in [('已到', '已到'), ('迟到', '迟到'), ('未到', '未到')]:
            frame = ttk.LabelFrame(scrollable_frame, text=label)
            frame.pack(fill=tk.BOTH, expand=True, pady=5, padx=5)
            
            # 创建树形视图
            columns = ('姓名', '学号', '签到时间') if status != '未到' else ('姓名', '学号')
            tree = ttk.Treeview(frame, columns=columns, show='headings', height=5)
            
            # 设置列标题
            for col in columns:
                tree.heading(col, text=col)
                # 根据列类型设置不同的宽度
                if col == '姓名':
                    tree.column(col, width=100)
                elif col == '学号':
                    tree.column(col, width=80)
                else:  # 签到时间
                    tree.column(col, width=60)
            
            # 添加滚动条
            tree_scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=tree.yview)
            tree.configure(yscrollcommand=tree_scrollbar.set)
            
            # 使用grid布局来更好地控制大小
            tree.grid(row=0, column=0, sticky='nsew')
            tree_scrollbar.grid(row=0, column=1, sticky='ns')
            
            # 配置grid权重
            frame.grid_columnconfigure(0, weight=1)
            frame.grid_rowconfigure(0, weight=1)
            
            status_frames[status] = tree
        
        # 保存当前记录用于搜索过滤
        self.current_records = {}
        
        # 添加记录到相应的树形视图中
        for status, tree in status_frames.items():
            self.current_records[tree] = records.get(status, [])
            for record in records.get(status, []):
                values = [record['name'], record['student_id']]
                if status != '未到' and record.get('timestamp'):
                    values.append(record['timestamp'].split()[1])
                tree.insert('', tk.END, values=values)
                # 添加调试信息
                print(f"添加{status}记录: {values}")
        
        return tab
    
    def refresh_records(self):
        # 清空所有标签页
        for tab in self.notebook.tabs():
            self.notebook.forget(tab)
        
        selected_course = self.course_var.get()
        selected_date = self.date_var.get()
        
        if not selected_course or not selected_date:
            return
        
        # 获取考勤汇总信息
        summaries = self.db.get_attendance_summary(course=selected_course, date=selected_date)
        
        # 为每个时间段创建一个标签页
        for summary in summaries:
            tab_title = f"{summary['start_time']}-{summary['end_time']}"
            tab = self.create_attendance_tab(tab_title, summary['records'])
            self.notebook.add(tab, text=tab_title)
    
    def choose_date(self):
        # 这里可以添加日期选择对话框的实现
        pass

class CameraSettingsDialog(tk.Toplevel):
    """摄像头设置对话框"""
    
    def __init__(self, parent, camera_manager):
        super().__init__(parent)
        self.camera_manager = camera_manager
        self.title("摄像头设置")
        
        # 获取屏幕尺寸并计算合适的窗口大小
        screen_width = parent.winfo_screenwidth()
        screen_height = parent.winfo_screenheight()
        
        # 计算窗口大小（屏幕的60%）
        window_width = int(screen_width * 0.6)
        window_height = int(screen_height * 0.7)
        
        # 设置最小和最大尺寸
        window_width = max(500, min(800, window_width))
        window_height = max(400, min(700, window_height))
        
        # 计算居中位置
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        
        self.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.minsize(500, 400)
        self.resizable(True, True)
        
        # 主框架
        main_frame = ttk.Frame(self, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        title_label = ttk.Label(main_frame, 
                               text="摄像头设置", 
                               font=('Microsoft YaHei UI', 16, 'bold'))
        title_label.pack(pady=(0, 20))
        
        # 摄像头列表框架
        list_frame = ttk.LabelFrame(main_frame, text="可用摄像头")
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        # 创建摄像头列表
        columns = ('索引', '名称', '分辨率', '帧率', '状态')
        self.camera_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=8)
        
        # 设置列标题和宽度
        self.camera_tree.heading('索引', text='索引')
        self.camera_tree.heading('名称', text='名称')
        self.camera_tree.heading('分辨率', text='分辨率')
        self.camera_tree.heading('帧率', text='帧率')
        self.camera_tree.heading('状态', text='状态')
        
        self.camera_tree.column('索引', width=60)
        self.camera_tree.column('名称', width=120)
        self.camera_tree.column('分辨率', width=100)
        self.camera_tree.column('帧率', width=80)
        self.camera_tree.column('状态', width=100)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.camera_tree.yview)
        self.camera_tree.configure(yscrollcommand=scrollbar.set)
        
        self.camera_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0), pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 10), pady=10)
        
        # 按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Button(button_frame, text="刷新摄像头", 
                  command=self.refresh_cameras).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="测试摄像头", 
                  command=self.test_camera).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="设为默认", 
                  command=self.set_default_camera).pack(side=tk.LEFT, padx=5)
        
        # 预览框架
        preview_frame = ttk.LabelFrame(main_frame, text="摄像头预览")
        preview_frame.pack(fill=tk.X, pady=(0, 20))
        
        self.preview_label = ttk.Label(preview_frame, text="选择摄像头后点击测试查看预览")
        self.preview_label.pack(padx=10, pady=20)
        
        # 底部按钮
        bottom_frame = ttk.Frame(main_frame)
        bottom_frame.pack(fill=tk.X)
        
        ttk.Button(bottom_frame, text="确定", 
                  command=self.destroy).pack(side=tk.RIGHT, padx=5)
        ttk.Button(bottom_frame, text="取消", 
                  command=self.destroy).pack(side=tk.RIGHT, padx=5)
        
        # 初始化摄像头列表
        self.refresh_cameras()
        
        # 预览相关变量
        self.preview_cap = None
        self.preview_running = False
    
    def refresh_cameras(self):
        """刷新摄像头列表"""
        # 清空现有列表
        for item in self.camera_tree.get_children():
            self.camera_tree.delete(item)
        
        # 重新检测摄像头
        self.camera_manager.detect_cameras()
        cameras = self.camera_manager.get_camera_list()
        current_camera = self.camera_manager.get_current_camera_index()
        
        # 添加摄像头到列表
        for camera in cameras:
            status = "当前使用" if camera['index'] == current_camera else "可用"
            
            # 测试摄像头状态
            if not self.camera_manager.test_camera(camera['index']):
                status = "不可用"
            
            self.camera_tree.insert('', tk.END, values=(
                camera['index'],
                camera['name'],
                camera['resolution'],
                f"{camera['fps']} fps" if camera['fps'] > 0 else "未知",
                status
            ))
    
    def test_camera(self):
        """测试选中的摄像头"""
        selected = self.camera_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择一个摄像头")
            return
        
        # 获取选中的摄像头索引
        item = self.camera_tree.item(selected[0])
        camera_index = int(item['values'][0])
        
        # 停止当前预览
        self.stop_preview()
        
        # 开始新的预览
        self.start_preview(camera_index)
    
    def start_preview(self, camera_index):
        """开始摄像头预览"""
        try:
            self.preview_cap = cv2.VideoCapture(camera_index)
            if not self.preview_cap.isOpened():
                raise ValueError(f"无法打开摄像头 {camera_index}")
            
            self.preview_running = True
            self.update_preview()
            
        except Exception as e:
            messagebox.showerror("错误", f"摄像头测试失败：{str(e)}")
    
    def update_preview(self):
        """更新预览画面"""
        if not self.preview_running or not self.preview_cap:
            return
        
        try:
            ret, frame = self.preview_cap.read()
            if ret:
                # 调整图像大小
                frame = cv2.resize(frame, (320, 240))
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # 转换为PhotoImage
                photo = PIL.ImageTk.PhotoImage(image=PIL.Image.fromarray(frame_rgb))
                self.preview_label.configure(image=photo, text="")
                self.preview_label.image = photo
                
                # 继续更新
                self.after(30, self.update_preview)
            else:
                self.stop_preview()
                self.preview_label.configure(text="摄像头预览失败", image="")
                
        except Exception as e:
            self.stop_preview()
            self.preview_label.configure(text=f"预览错误：{str(e)}", image="")
    
    def stop_preview(self):
        """停止预览"""
        self.preview_running = False
        if self.preview_cap:
            self.preview_cap.release()
            self.preview_cap = None
    
    def set_default_camera(self):
        """设置默认摄像头"""
        selected = self.camera_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择一个摄像头")
            return
        
        # 获取选中的摄像头索引
        item = self.camera_tree.item(selected[0])
        camera_index = int(item['values'][0])
        
        # 测试摄像头是否可用
        if not self.camera_manager.test_camera(camera_index):
            messagebox.showerror("错误", "选中的摄像头不可用")
            return
        
        # 设置为默认摄像头
        for i, camera in enumerate(self.camera_manager.get_camera_list()):
            if camera['index'] == camera_index:
                self.camera_manager.set_current_camera(i)
                break
        
        messagebox.showinfo("成功", f"已设置摄像头 {camera_index} 为默认摄像头")
        self.refresh_cameras()
    
    def destroy(self):
        """关闭对话框"""
        self.stop_preview()
        super().destroy()

class FaceAttendanceSystem:
    def __init__(self):
        # 初始化数据库连接
        self.db = Database()
        # 初始化摄像头管理器
        self.camera_manager = CameraManager()
        # 初始化窗口
        self.window = tk.Tk()
        # 设置窗口标题
        self.window.title("课堂人脸签到系统")
        
        # 获取屏幕尺寸
        screen_width = self.window.winfo_screenwidth()
        screen_height = self.window.winfo_screenheight()
        
        # 计算合适的窗口大小（屏幕的80%）
        window_width = int(screen_width * 0.8)
        window_height = int(screen_height * 0.8)
        
        # 计算窗口居中位置
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        
        # 设置窗口大小和位置
        self.window.geometry(f"{window_width}x{window_height}+{x}+{y}")
        
        # 设置最小窗口大小
        self.window.minsize(800, 600)
        
        # 允许窗口调整大小
        self.window.resizable(True, True)
        
        # 绑定窗口大小变化事件
        self.window.bind('<Configure>', self.on_window_resize)
        
        # 设置主题颜色和样式
        self.setup_styles()
        # 设置GUI界面
        self.setup_gui()
        
    def on_window_resize(self, event):
        """处理窗口大小变化事件"""
        # 只处理主窗口的大小变化事件，并且确保GUI已经完全初始化
        if event.widget == self.window and hasattr(self, 'gui_initialized'):
            # 获取当前窗口大小
            width = self.window.winfo_width()
            height = self.window.winfo_height()
            
            # 根据窗口大小调整字体大小
            if hasattr(self, 'dynamic_font_size'):
                self.adjust_font_sizes(width, height)
            
            # 调整组件布局
            if hasattr(self, 'notebook'):
                self.adjust_layout(width, height)
    
    def adjust_font_sizes(self, width, height):
        """根据窗口大小调整字体大小"""
        # 计算基础字体大小（基于窗口宽度）
        base_font_size = max(8, min(12, int(width / 80)))
        title_font_size = base_font_size + 4
        subtitle_font_size = base_font_size + 1
        button_font_size = base_font_size + 1
        
        # 更新样式
        style = ttk.Style()
        style.configure('Title.TLabel', font=('Microsoft YaHei UI', title_font_size, 'bold'))
        style.configure('Subtitle.TLabel', font=('Microsoft YaHei UI', subtitle_font_size))
        
        # 更新按钮样式，保持原有的颜色配置
        style.configure('Primary.TButton',
                        font=('Microsoft YaHei UI', button_font_size, 'bold'),
                        background=self.colors['primary'],
                        foreground='black')
        
        style.configure('Success.TButton',
                        font=('Microsoft YaHei UI', button_font_size, 'bold'),
                        background=self.colors['success'],
                        foreground='black')
        
        # 更新默认样式（但不覆盖按钮样式）
        style.configure('TLabel', font=('Microsoft YaHei UI', base_font_size))
        style.configure('TEntry', font=('Microsoft YaHei UI', base_font_size))
        style.configure('TCombobox', font=('Microsoft YaHei UI', base_font_size))
        
        # 更新时间标签字体
        if hasattr(self, 'time_label'):
            self.time_label.config(font=('Microsoft YaHei UI', subtitle_font_size))
    
    def adjust_layout(self, width, height):
        """根据窗口大小调整布局"""
        # 调整按钮布局 - 使用grid布局而不是pack
        if hasattr(self, 'button_row1') and hasattr(self, 'button_row2'):
            # 注意：这里不需要重新布局，因为我们使用的是grid布局
            # grid布局会自动适应容器大小
            pass
        
    def setup_styles(self):
        # 定义颜色方案
        self.colors = {
            'primary': '#2196F3',  # 主色调：蓝色
            'secondary': '#4CAF50',  # 次要色调：绿色
            'background': '#F5F5F5',  # 背景色：浅灰
            'text': '#333333',  # 文字颜色：深灰
            'success': '#4CAF50',  # 成功色：绿色
            'warning': '#FFC107',  # 警告色：黄色
            'error': '#F44336'  # 错误色：红色
        }
        
        # 配置全局样式
        style = ttk.Style()
        style.configure('.',  # 默认样式
                        font=('Microsoft YaHei UI', 10),
                        background=self.colors['background'])
        
        # 配置按钮样式
        style.configure('Primary.TButton',
                        font=('Microsoft YaHei UI', 11, 'bold'),
                        background=self.colors['primary'],
                        foreground='black')
        
        style.configure('Success.TButton',
                        font=('Microsoft YaHei UI', 11, 'bold'),
                        background=self.colors['success'],
                        foreground='black')
        
        # 配置标签样式
        style.configure('Title.TLabel',
                        font=('Microsoft YaHei UI', 16, 'bold'),
                        foreground=self.colors['primary'])
        
        style.configure('Subtitle.TLabel',
                        font=('Microsoft YaHei UI', 12),
                        foreground=self.colors['text'])
        
        # 配置框架样式
        style.configure('Card.TFrame',
                        background='white',
                        relief='raised',
                        borderwidth=1)
    
    def setup_gui(self):
        # 设置窗口背景色
        self.window.configure(bg=self.colors['background'])
        
        # 创建主框架
        main_frame = ttk.Frame(self.window, style='Card.TFrame')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 添加标题区域
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, padx=10, pady=(10, 5))
        
        title_label = ttk.Label(title_frame, 
                text="课堂人脸签到系统", 
                style='Title.TLabel')
        title_label.pack(side=tk.LEFT)
        
        # 添加实时时间显示
        self.time_label = ttk.Label(title_frame, 
                                    font=('Microsoft YaHei UI', 12),
                                    foreground=self.colors['primary'])
        self.time_label.pack(side=tk.RIGHT)
        self.update_time()
        
        # 创建功能按钮区
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 第一行按钮
        self.button_row1 = ttk.Frame(button_frame)
        self.button_row1.pack(fill=tk.X, pady=(0, 5))
        
        # 主要功能按钮
        self.add_student_btn = ttk.Button(self.button_row1,
                    text="添加学生",
                    style='Primary.TButton',
                    command=self.add_student,
                    width=15)
        self.add_student_btn.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        self.view_students_btn = ttk.Button(self.button_row1,
                    text="学生列表",
                    style='Primary.TButton',
                    command=self.view_students,
                    width=15)
        self.view_students_btn.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        self.manage_courses_btn = ttk.Button(self.button_row1,
                    text="课程管理",
                    style='Primary.TButton',
                    command=self.manage_courses,
                    width=15)
        self.manage_courses_btn.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        self.start_attendance_btn = ttk.Button(self.button_row1,
                    text="开始签到",
                    style='Success.TButton',
                    command=self.start_attendance,
                    width=15)
        self.start_attendance_btn.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # 第二行按钮
        self.button_row2 = ttk.Frame(button_frame)
        self.button_row2.pack(fill=tk.X)
        
        self.camera_settings_btn = ttk.Button(self.button_row2,
                    text="摄像头设置",
                    style='Primary.TButton',
                    command=self.camera_settings,
                    width=15)
        self.camera_settings_btn.pack(side=tk.LEFT, padx=5)
        
        # 显示当前摄像头信息
        self.camera_info_label = ttk.Label(self.button_row2,
                text=f"当前摄像头: {self.get_current_camera_info()}",
                font=('Microsoft YaHei UI', 10))
        self.camera_info_label.pack(side=tk.LEFT, padx=20)
        
        # 添加系统状态区
        status_frame = ttk.LabelFrame(main_frame, text="系统状态")
        status_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 添加当前课程信息
        current_course_frame = ttk.Frame(status_frame)
        current_course_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(current_course_frame, 
                text="当前课程:",
                font=('Microsoft YaHei UI', 11, 'bold')).pack(side=tk.LEFT, padx=5)
        
        self.current_course_label = ttk.Label(current_course_frame,
                text="无",
                font=('Microsoft YaHei UI', 11),
                foreground=self.colors['primary'])
        self.current_course_label.pack(side=tk.LEFT, padx=5)
        
        # 添加课程选择和日期选择
        filter_frame = ttk.Frame(status_frame)
        filter_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # 第一行：课程选择和日期选择
        filter_row1 = ttk.Frame(filter_frame)
        filter_row1.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(filter_row1, text="选择课程:").pack(side=tk.LEFT, padx=5)
        self.course_var = tk.StringVar()
        self.course_combo = ttk.Combobox(filter_row1, textvariable=self.course_var, width=20)
        self.course_combo.pack(side=tk.LEFT, padx=5)
        
        ttk.Label(filter_row1, text="日期:").pack(side=tk.LEFT, padx=5)
        current_date = time.strftime('%Y-%m-%d')
        self.date_var = tk.StringVar(value=current_date)
        
        # 使用 DateEntry
        self.date_picker = DateEntry(filter_row1, 
                                   width=12,
                                   background='darkblue',
                                   foreground='white',
                                   borderwidth=2,
                                   date_pattern='yyyy-mm-dd',
                                   textvariable=self.date_var)
        self.date_picker.pack(side=tk.LEFT, padx=5)
        
        # 添加快速日期选择按钮
        ttk.Button(filter_row1, 
                  text="今天",
                  command=lambda: [self.date_var.set(time.strftime('%Y-%m-%d')), 
                                 self.refresh_stats()]).pack(side=tk.LEFT, padx=5)
        
        # 第二行：搜索框
        filter_row2 = ttk.Frame(filter_frame)
        filter_row2.pack(fill=tk.X, pady=(0, 5))
        
        ttk.Label(filter_row2, text="搜索:").pack(side=tk.LEFT, padx=5)
        self.search_var = tk.StringVar()
        self.search_var.trace('w', lambda *args: self.filter_records())
        search_entry = ttk.Entry(filter_row2, textvariable=self.search_var, width=20)
        search_entry.pack(side=tk.LEFT, padx=5)
        
        # 绑定日期选择事件
        self.date_picker.bind("<<DateEntrySelected>>", lambda e: self.refresh_stats())
        
        # 按钮区
        button_frame2 = ttk.Frame(status_frame)
        button_frame2.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(button_frame2, text="刷新统计", 
                    command=self.refresh_stats).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame2, text="导出数据",
                    command=self.export_data).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame2, text="清除记录",
                    command=self.clear_records).pack(side=tk.LEFT, padx=5)
        
        # 创建统计信息和详细记录的容器
        content_frame = ttk.Frame(status_frame)
        content_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 创建笔记本控件用于显示不同时间段的考勤记录
        self.notebook = ttk.Notebook(content_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # 更新课程列表
        self.update_course_list()
        
        # 绑定课程选择变更事件
        self.course_var.trace('w', lambda *args: self.refresh_stats())
        self.date_var.trace('w', lambda *args: self.refresh_stats())
        
        # 初始化统计信息
        self.refresh_stats()
        
        # 添加版权信息
        footer_frame = ttk.Frame(main_frame)
        footer_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(footer_frame,
                text="© 2024 课堂人脸签到系统 - 支持响应式布局",
                font=('Microsoft YaHei UI', 9),
                foreground='#666666').pack(side=tk.RIGHT)
        
        # 标记动态字体已启用
        self.dynamic_font_size = True
        
        # 标记GUI已完全初始化
        self.gui_initialized = True
    
    def update_time(self):
        """更新实时时间显示"""
        current_time = time.strftime('%Y-%m-%d %H:%M:%S')
        self.time_label.config(text=current_time)
        
        # 更新当前课程显示
        if hasattr(self, 'current_course_label'):
            try:
                current_course = self.db.get_current_course()
                if current_course:
                    self.current_course_label.config(
                        text=f"{current_course['name']} ({current_course['start_time']}-{current_course['end_time']})",
                        foreground=self.colors['success']
                    )
                else:
                    self.current_course_label.config(
                        text="无",
                        foreground=self.colors['text']
                    )
            except:
                self.current_course_label.config(
                    text="获取课程信息失败",
                    foreground=self.colors['error']
                )
        
        self.window.after(1000, self.update_time)  # 每秒更新一次
    
    def start_auto_refresh(self):
        """启动自动刷新"""
        self.refresh_stats()
        self.window.after(5000, self.start_auto_refresh)  # 每5秒刷新一次
    
    def filter_records(self):
        """根据搜索文本过滤记录"""
        search_text = self.search_var.get().lower()
        
        # 遍历所有标签页
        for tab in self.notebook.tabs():
            tab_frame = self.notebook.select(tab)
            tab_widget = self.notebook.nametowidget(tab_frame)
            
            # 遍历所有状态框架
            for child in tab_widget.winfo_children():
                if isinstance(child, ttk.LabelFrame):
                    # 获取树形视图
                    for widget in child.winfo_children():
                        if isinstance(widget, ttk.Treeview):
                            tree = widget
                            # 清空现有项目
                            for item in tree.get_children():
                                tree.delete(item)
                            
                            # 重新添加匹配的项目
                            for record in self.current_records.get(tree, []):
                                if (search_text in record['name'].lower() or 
                                    search_text in record['student_id'].lower()):
                                    values = [record['name'], record['student_id']]
                                    if record.get('timestamp'):
                                        values.append(record['timestamp'].split()[1])
                                    tree.insert('', tk.END, values=values)
    
    def export_data(self):
        """导出考勤数据"""
        try:
            # 获取选择的课程和日期
            course = self.course_var.get()
            date = self.date_var.get()
            
            if not course or course == '所有课程':
                messagebox.showerror('错误', '请选择课程')
                return
                
            if not date:
                messagebox.showerror('错误', '请选择日期')
                return
            
            # 获取考勤汇总信息
            summaries = self.db.get_attendance_summary(course=course, date=date)
            if not summaries:
                messagebox.showerror('错误', '未找到考勤记录')
                return
            
            # 创建Excel工作簿
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = f"{course}_{date}"
            
            # 设置表头
            headers = ['姓名', '学号', '签到时间', '状态']
            for col, header in enumerate(headers, 1):
                ws.cell(row=1, column=col, value=header)
            
            # 写入数据
            row = 2
            for summary in summaries:
                time_slot = f"{summary['start_time']}-{summary['end_time']}"
                ws.cell(row=row, column=1, value=f"时间段：{time_slot}")
                row += 1
                
                for status in ['已到', '迟到', '未到']:
                    records = summary['records'].get(status, [])
                    for record in records:
                        ws.cell(row=row, column=1, value=record['name'])
                        ws.cell(row=row, column=2, value=record['student_id'])
                        ws.cell(row=row, column=3, value=record.get('timestamp', ''))
                        ws.cell(row=row, column=4, value=status)
                        row += 1
                
                # 添加空行分隔不同时间段
                row += 1
            
            # 添加统计信息
            stats = self.db.get_course_attendance_stats(course, date)
            if stats:
                row += 1
                ws.cell(row=row, column=1, value="统计信息")
                row += 1
                ws.cell(row=row, column=1, value=f"总人数：{stats['total_students']}")
                ws.cell(row=row, column=2, value=f"已到：{stats['present_count']}")
                row += 1
                ws.cell(row=row, column=1, value=f"迟到：{stats['late_count']}")
                ws.cell(row=row, column=2, value=f"未到：{stats['not_present_count']}")
                row += 1
                ws.cell(row=row, column=1, value=f"出勤率：{stats['attendance_rate']:.1f}%")
            
            # 调整列宽
            for col in ws.columns:
                max_length = 0
                column = col[0].column_letter
                for cell in col:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = (max_length + 2)
                ws.column_dimensions[column].width = adjusted_width
            
            # 让用户选择保存位置
            file_path = filedialog.asksaveasfilename(
                defaultextension='.xlsx',
                filetypes=[('Excel 文件', '*.xlsx')],
                initialfile=f"{course}_{date}_考勤记录.xlsx",
                title='保存考勤记录'
            )
            
            if file_path:
                wb.save(file_path)
                messagebox.showinfo('成功', '考勤数据已导出')
            
        except Exception as e:
            print(f"导出数据时出错：{str(e)}")
            messagebox.showerror('错误', '导出数据失败')
    
    def create_attendance_tab(self, title, records):
        """创建考勤记录标签页"""
        # 添加调试信息
        print(f"创建标签页: {title}")
        print(f"记录数据: {records}")
        
        # 创建标签页框架
        tab = ttk.Frame(self.notebook, padding="10")
        
        # 创建统计信息框架
        stats_frame = ttk.LabelFrame(tab, text="考勤统计")
        stats_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 创建统计信息网格
        stats_grid = ttk.Frame(stats_frame)
        stats_grid.pack(fill=tk.X, padx=10, pady=10)
        
        # 计算统计数据
        total_students = sum(len(records.get(status, [])) for status in ['已到', '迟到', '未到'])
        present_count = len(records.get('已到', []))
        late_count = len(records.get('迟到', []))
        not_present_count = len(records.get('未到', []))
        attendance_rate = (present_count + late_count) / total_students * 100 if total_students > 0 else 0
        
        # 添加调试信息
        print(f"未到人数: {not_present_count}")
        print(f"未到记录: {records.get('未到', [])}")
        
        # 创建统计信息标签
        stats = [
            ("总人数", total_students),
            ("已到", present_count),
            ("迟到", late_count),
            ("未到", not_present_count),
            ("出勤率", f"{attendance_rate:.1f}%")
        ]
        
        for i, (label, value) in enumerate(stats):
            row = i // 3
            col = i % 3
            frame = ttk.Frame(stats_grid)
            frame.grid(row=row, column=col, padx=10, pady=5, sticky='w')
            
            ttk.Label(frame, text=f"{label}:", font=('Microsoft YaHei UI', 10)).pack(side=tk.LEFT)
            ttk.Label(frame, text=str(value), font=('Microsoft YaHei UI', 10, 'bold')).pack(side=tk.LEFT, padx=5)
        
        # 创建记录显示框架
        records_frame = ttk.LabelFrame(tab, text="考勤记录")
        records_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 创建画布和滚动条
        canvas = tk.Canvas(records_frame)
        scrollbar = ttk.Scrollbar(records_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        # 配置画布
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # 放置画布和滚动条
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 创建三个子框架用于显示不同状态的考勤记录
        status_frames = {}
        for status, label in [('已到', '已到'), ('迟到', '迟到'), ('未到', '未到')]:
            frame = ttk.LabelFrame(scrollable_frame, text=label)
            frame.pack(fill=tk.BOTH, expand=True, pady=5, padx=5)
            
            # 创建树形视图
            columns = ('姓名', '学号', '签到时间') if status != '未到' else ('姓名', '学号')
            tree = ttk.Treeview(frame, columns=columns, show='headings', height=5)
            
            # 设置列标题
            for col in columns:
                tree.heading(col, text=col)
                # 根据列类型设置不同的宽度
                if col == '姓名':
                    tree.column(col, width=100)
                elif col == '学号':
                    tree.column(col, width=80)
                else:  # 签到时间
                    tree.column(col, width=60)
            
            # 添加滚动条
            tree_scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=tree.yview)
            tree.configure(yscrollcommand=tree_scrollbar.set)
            
            # 使用grid布局来更好地控制大小
            tree.grid(row=0, column=0, sticky='nsew')
            tree_scrollbar.grid(row=0, column=1, sticky='ns')
            
            # 配置grid权重
            frame.grid_columnconfigure(0, weight=1)
            frame.grid_rowconfigure(0, weight=1)
            
            status_frames[status] = tree
        
        # 保存当前记录用于搜索过滤
        self.current_records = {}
        
        # 添加记录到相应的树形视图中
        for status, tree in status_frames.items():
            self.current_records[tree] = records.get(status, [])
            for record in records.get(status, []):
                values = [record['name'], record['student_id']]
                if status != '未到' and record.get('timestamp'):
                    values.append(record['timestamp'].split()[1])
                tree.insert('', tk.END, values=values)
                # 添加调试信息
                print(f"添加{status}记录: {values}")
        
        return tab
    
    def update_course_list(self):
        """更新课程下拉列表"""
        courses = self.db.get_all_courses()
        course_names = [course['name'] for course in courses]
        self.course_combo['values'] = ['所有课程'] + course_names
        if not self.course_var.get() and course_names:
            self.course_combo.set('所有课程')
    
    def refresh_stats(self):
        """刷新统计信息"""
        try:
            # 获取选择的课程和日期
            course = self.course_var.get()
            date = self.date_var.get()
            
            if not course or course == '所有课程':
                return
                
            if not date:
                return
            
            # 获取考勤汇总信息
            summaries = self.db.get_attendance_summary(course=course, date=date)
            if not summaries:
                return
            
            # 清空所有标签页
            for tab in self.notebook.tabs():
                self.notebook.forget(tab)
            
            # 为每个时间段创建一个标签页
            for summary in summaries:
                tab_title = f"{summary['start_time']}-{summary['end_time']}"
                tab = self.create_attendance_tab(tab_title, summary['records'])
                self.notebook.add(tab, text=tab_title)
            
        except Exception as e:
            print(f"刷新统计信息时出错：{str(e)}")
    
    def refresh_records(self):
        """刷新详细记录显示"""
        try:
            # 清空现有记录
            for item in self.records_tree.get_children():
                self.records_tree.delete(item)
            
            # 获取选择的课程、日期和状态
            course = self.course_var.get()
            date = self.date_var.get()
            status = self.status_var.get()
            
            if not all([course, date, status]) or course == '所有课程':
                return
            
            # 获取考勤汇总信息
            summaries = self.db.get_attendance_summary(course=course, date=date)
            if not summaries:
                return
            
            # 显示选中状态的记录
            for summary in summaries:
                time_slot = f"{summary['start_time']}-{summary['end_time']}"
                records = summary['records'].get(status, [])
                
                for record in records:
                    values = [record['name'], record['student_id']]
                    if status in ['已到', '迟到', '未到']:
                        # 只显示时间部分，不显示日期
                        time_str = record['timestamp'].split()[1]
                        values.append(time_str)
                    else:
                        values.append('')
                    self.records_tree.insert('', tk.END, values=values)
                    
        except Exception as e:
            print(f"刷新记录显示时出错：{str(e)}")
    
    def get_current_camera_info(self):
        """获取当前摄像头信息"""
        cameras = self.camera_manager.get_camera_list()
        current_index = self.camera_manager.get_current_camera_index()
        
        for camera in cameras:
            if camera['index'] == current_index:
                return camera['name']
        return f"摄像头 {current_index}"
    
    def camera_settings(self):
        """打开摄像头设置对话框"""
        dialog = CameraSettingsDialog(self.window, self.camera_manager)
        dialog.grab_set()
        
        # 等待对话框关闭后更新摄像头信息显示
        self.window.wait_window(dialog)
        self.camera_info_label.config(text=f"当前摄像头: {self.get_current_camera_info()}")
    
    def add_student(self):
        # 创建一个学生对话框，传入窗口、数据库对象和摄像头管理器
        dialog = StudentDialog(self.window, self.db, self.camera_manager)
        # 设置对话框为模态对话框，即用户必须先关闭对话框才能操作其他窗口
        dialog.grab_set()  # 模态对话框
        
    def view_students(self):
        # 创建学生列表对话框
        dialog = StudentListDialog(self.window, self.db)
        # 设置对话框为模态对话框
        dialog.grab_set()  # 模态对话框
        
    def manage_courses(self):
        dialog = CourseDialog(self.window, self.db)
        dialog.grab_set()
    
    def start_attendance(self):
        """开始签到"""
        try:
            # 获取当前课程
            current_course = self.db.get_current_course()
            if not current_course:
                messagebox.showerror("错误", "当前时间没有课程需要签到！")
                return
            
            # 启动签到窗口
            self._start_attendance(current_course)
        except Exception as e:
            messagebox.showerror("错误", f"启动签到失败：{str(e)}")
    
    def _start_attendance(self, current_course):
        """实际的签到窗口实现"""
        course_name = current_course['name']
        
        # 获取屏幕尺寸
        screen_width = self.window.winfo_screenwidth()
        screen_height = self.window.winfo_screenheight()
        
        # 计算签到窗口大小（屏幕的90%）
        window_width = int(screen_width * 0.9)
        window_height = int(screen_height * 0.9)
        
        # 计算窗口居中位置
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        
        # 创建签到窗口
        attendance_window = tk.Toplevel(self.window)
        attendance_window.title(f"多人课堂签到 - {course_name}")
        attendance_window.geometry(f"{window_width}x{window_height}+{x}+{y}")
        attendance_window.minsize(800, 600)
        attendance_window.resizable(True, True)
        
        # 创建界面元素
        main_frame = ttk.Frame(attendance_window, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 显示课程信息
        info_frame = ttk.LabelFrame(main_frame, text="课程信息")
        info_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 计算迟到时间
        start_hour, start_minute = map(int, current_course['start_time'].split(':'))
        start_minutes = start_hour * 60 + start_minute
        late_minutes = start_minutes + 5  # 5分钟宽限时间
        late_hour = late_minutes // 60
        late_minute = late_minutes % 60
        late_time = f"{late_hour:02d}:{late_minute:02d}"
        
        info_text = (f"课程：{course_name}\n"
                    f"时间：{current_course['start_time']}-{current_course['end_time']}\n"
                    f"迟到时间：{late_time}\n"
                    f"说明：支持多人同时签到，{current_course['start_time']}至{late_time}为正常签到时间")
        
        ttk.Label(info_frame, 
                text=info_text,
                font=('Microsoft YaHei UI', 12)).pack(padx=10, pady=10)
        
        # 摄像头预览标签
        camera_frame = ttk.LabelFrame(main_frame, text="摄像头预览 - 多人签到")
        camera_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 摄像头控制框架
        camera_control_frame = ttk.Frame(camera_frame)
        camera_control_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(camera_control_frame, text="摄像头:").pack(side=tk.LEFT, padx=5)
        
        # 摄像头选择下拉框
        camera_var = tk.StringVar()
        camera_combo = ttk.Combobox(camera_control_frame,
                                   textvariable=camera_var,
                                   values=self.camera_manager.get_camera_descriptions(),
                                   width=30,
                                   state="readonly")
        camera_combo.pack(side=tk.LEFT, padx=5)
        
        # 设置当前摄像头
        current_camera_index = self.camera_manager.get_current_camera_index()
        for i, camera in enumerate(self.camera_manager.get_camera_list()):
            if camera['index'] == current_camera_index:
                if i < len(self.camera_manager.get_camera_descriptions()):
                    camera_combo.set(self.camera_manager.get_camera_descriptions()[i])
                break
        
        # 切换摄像头按钮
        def switch_camera():
            selected_index = camera_combo.current()
            if selected_index >= 0:
                self.camera_manager.set_current_camera(selected_index)
                # 重启摄像头
                nonlocal cap
                if cap and cap.isOpened():
                    cap.release()
                try:
                    new_camera_index = self.camera_manager.get_current_camera_index()
                    cap = cv2.VideoCapture(new_camera_index)
                    if not cap.isOpened():
                        raise ValueError(f"无法打开摄像头 {new_camera_index}")
                    status_label.config(text=f"已切换到摄像头 {new_camera_index}", foreground="green")
                except Exception as e:
                    status_label.config(text=f"摄像头切换失败：{str(e)}", foreground="red")
        
        ttk.Button(camera_control_frame, text="切换", command=switch_camera).pack(side=tk.LEFT, padx=5)
        
        camera_label = ttk.Label(camera_frame)
        camera_label.pack(padx=10, pady=10)
        
        # 添加使用说明
        help_text = ("使用说明：\n"
                    "• 蓝色框：标识检测到的人脸\n"
                    "• 签到状态区：显示实时识别到的学生信息\n"
                    "• 签到记录区：仅作统计用途，每个学生只显示一次")
        
        ttk.Label(camera_frame, text=help_text, font=('Microsoft YaHei UI', 9), 
                 foreground='#666666').pack(padx=10, pady=(0, 10))
        
        # 状态显示
        status_frame = ttk.LabelFrame(main_frame, text="签到状态")
        status_frame.pack(fill=tk.X, pady=(0, 10))
        
        status_label = ttk.Label(status_frame, text="等待识别...", font=('Arial', 12))
        status_label.pack(padx=10, pady=10)
        
        # 签到记录显示
        record_frame = ttk.LabelFrame(main_frame, text="实时签到记录")
        record_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建上下分栏
        top_record_frame = ttk.Frame(record_frame)
        top_record_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # 实时统计信息
        stats_frame = ttk.Frame(top_record_frame)
        stats_frame.pack(fill=tk.X, pady=(0, 5))
        
        # 统计标签
        stats_label = ttk.Label(stats_frame, text="签到统计：已签到 0 人", 
                               font=('Microsoft YaHei UI', 10, 'bold'))
        stats_label.pack(side=tk.LEFT)
        
        # 刷新按钮
        refresh_btn = ttk.Button(stats_frame, text="刷新统计", 
                                command=lambda: update_stats())
        refresh_btn.pack(side=tk.RIGHT)
        
        # 签到记录表格
        bottom_record_frame = ttk.Frame(record_frame)
        bottom_record_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=(0, 5))
        
        columns = ('姓名', '学号', '签到时间', '状态')
        tree = ttk.Treeview(bottom_record_frame, columns=columns, show='headings')
        for col in columns:
            tree.heading(col, text=col)
            if col == '姓名':
                tree.column(col, width=120)
            elif col == '学号':
                tree.column(col, width=100)
            elif col == '签到时间':
                tree.column(col, width=100)
            else:  # 状态
                tree.column(col, width=80)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(bottom_record_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 统计更新函数
        def update_stats():
            try:
                # 获取当前课程的签到记录
                current_date = time.strftime('%Y-%m-%d')
                records = self.db.get_attendance_records(course=course_name, date=current_date)
                
                # 过滤当前时间段的记录
                current_records = [r for r in records if r['course_time'] == current_course['start_time']]
                
                # 统计不同状态的人数
                present_count = len([r for r in current_records if r['status'] == '已到'])
                late_count = len([r for r in current_records if r['status'] == '迟到'])
                total_signed = present_count + late_count
                
                # 更新统计显示
                stats_text = f"签到统计：已签到 {total_signed} 人 (正常 {present_count} 人，迟到 {late_count} 人)"
                stats_label.config(text=stats_text)
                
            except Exception as e:
                print(f"更新统计信息时出错：{str(e)}")
        
        # 初始化统计
        update_stats()
        
        # 加载已有的签到记录（仅作统计显示）
        def load_existing_records():
            try:
                current_date = time.strftime('%Y-%m-%d')
                records = self.db.get_attendance_records(course=course_name, date=current_date)
                
                # 过滤当前时间段的记录
                current_records = [r for r in records if r['course_time'] == current_course['start_time']]
                
                # 显示已有记录
                for record in current_records:
                    student_info = next((s for s in self.db.get_all_students() 
                                       if s['student_id'] == record['student_id']), None)
                    if student_info:
                        tree.insert('', 'end', values=(
                            student_info['name'],
                            record['student_id'],
                            record['timestamp'].split()[1],
                            record['status']
                        ))
            except Exception as e:
                print(f"加载已有记录时出错：{str(e)}")
        
        # 加载已有记录
        load_existing_records()
        
        # 结束签到按钮和快速查询
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        # 快速查询框
        ttk.Label(button_frame, text="快速查询签到状态:").pack(side=tk.LEFT, padx=5)
        query_var = tk.StringVar()
        query_entry = ttk.Entry(button_frame, textvariable=query_var, width=15)
        query_entry.pack(side=tk.LEFT, padx=5)
        
        query_result_label = ttk.Label(button_frame, text="", font=('Microsoft YaHei UI', 10, 'bold'))
        query_result_label.pack(side=tk.LEFT, padx=10)
        
        def quick_query():
            query_text = query_var.get().strip()
            if not query_text:
                query_result_label.config(text="请输入姓名或学号", foreground="red")
                return
            
            try:
                # 获取当前课程的签到记录
                current_date = time.strftime('%Y-%m-%d')
                records = self.db.get_attendance_records(course=course_name, date=current_date)
                
                # 查找匹配的记录
                found_record = None
                for record in records:
                    if record['course_time'] == current_course['start_time']:
                        # 获取学生信息
                        student_info = next((s for s in self.db.get_all_students() 
                                           if s['student_id'] == record['student_id']), None)
                        if student_info and (query_text in student_info['name'] or query_text in record['student_id']):
                            found_record = record
                            break
                
                if found_record:
                    student_info = next((s for s in self.db.get_all_students() 
                                       if s['student_id'] == found_record['student_id']), None)
                    query_result_label.config(
                        text=f"{student_info['name']} - {found_record['status']} ✓",
                        foreground="green"
                    )
                else:
                    query_result_label.config(text="未找到签到记录", foreground="red")
                    
            except Exception as e:
                query_result_label.config(text="查询出错", foreground="red")
        
        ttk.Button(button_frame, text="查询", command=quick_query).pack(side=tk.LEFT, padx=5)
        
        # 绑定回车键
        query_entry.bind('<Return>', lambda e: quick_query())
        
        ttk.Button(button_frame, text="结束签到", command=attendance_window.destroy).pack(side=tk.RIGHT, padx=5)
        
        # 用于存储最近识别到的人脸时间和持续显示的人脸框
        last_recognition_time = {}
        persistent_face_boxes = {}  # 存储持续显示的人脸框信息
        face_tracking_id = 0  # 用于分配人脸跟踪ID
        
        # 存储已签到学生的记录项，用于移动到顶部
        signed_student_items = {}
        
        def move_student_to_top(student_id, student_info):
            """显示已签到学生的状态信息，但不在记录中重复显示"""
            try:
                # 查找该学生的签到记录
                current_date = time.strftime('%Y-%m-%d')
                records = self.db.get_attendance_records(course=course_name, date=current_date)
                
                student_record = None
                for record in records:
                    if (record['student_id'] == student_id and 
                        record['course_time'] == current_course['start_time']):
                        student_record = record
                        break
                
                if student_record:
                    # 只在状态栏显示，不在记录列表中重复显示
                    status_label.config(
                        text=f"检测到已签到学生：{student_info['name']}\n学号：{student_id}\n签到时间：{student_record['timestamp'].split()[1]}\n状态：{student_record['status']}",
                        foreground="blue"
                    )
                    
            except Exception as e:
                print(f"显示学生状态时出错：{str(e)}")
        
        def calculate_face_distance(face1, face2):
            """计算两个人脸位置的距离"""
            top1, right1, bottom1, left1 = face1
            top2, right2, bottom2, left2 = face2
            center1_x, center1_y = (left1 + right1) / 2, (top1 + bottom1) / 2
            center2_x, center2_y = (left2 + right2) / 2, (top2 + bottom2) / 2
            return ((center1_x - center2_x) ** 2 + (center1_y - center2_y) ** 2) ** 0.5
        
        def match_faces_to_existing(current_faces, existing_faces, max_distance=100):
            """将当前检测到的人脸匹配到已存在的人脸框"""
            matches = {}
            used_existing = set()
            
            for i, current_face in enumerate(current_faces):
                best_match = None
                best_distance = float('inf')
                
                for face_key, existing_face in existing_faces.items():
                    if face_key in used_existing:
                        continue
                    
                    distance = calculate_face_distance(current_face, existing_face['location'])
                    if distance < best_distance and distance < max_distance:
                        best_distance = distance
                        best_match = face_key
                
                if best_match:
                    matches[i] = best_match
                    used_existing.add(best_match)
            
            return matches
        
        def update_frame():
            nonlocal face_tracking_id
            
            if not hasattr(update_frame, 'frame_count'):
                update_frame.frame_count = 0
            
            try:
                ret, frame = cap.read()
                if ret:
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    
                    if update_frame.frame_count % 3 == 0:  # 每3帧处理一次人脸识别，提高稳定性
                        face_locations = face_recognition.face_locations(frame_rgb)
                        
                        # 用于存储本次识别的结果
                        current_recognitions = []
                        current_time = time.time()
                        
                        # 如果检测到人脸，进行识别
                        if face_locations:
                            # 将当前人脸匹配到已存在的人脸框
                            face_matches = match_faces_to_existing(face_locations, persistent_face_boxes)
                            
                            face_encodings = face_recognition.face_encodings(frame_rgb, face_locations)
                            
                            # 遍历每个检测到的人脸
                            for i, (face_encoding, (top, right, bottom, left)) in enumerate(zip(face_encodings, face_locations)):
                                # 检查人脸质量
                                face_image = frame_rgb[top:bottom, left:right]
                                face_height, face_width = face_image.shape[:2]
                                min_face_size = 80
                                
                                # 确定人脸框的key
                                if i in face_matches:
                                    face_key = face_matches[i]
                                else:
                                    face_tracking_id += 1
                                    face_key = f"track_{face_tracking_id}"
                                
                                # 默认人脸框信息 - 统一使用蓝色
                                box_color = (0, 100, 255)  # 蓝色框，统一标识人脸
                                label_text = "检测中..."
                                
                                if face_height >= min_face_size and face_width >= min_face_size:
                                    matches = self.db.compare_faces(face_encoding)
                                    if matches:
                                        student_id = matches[0]
                                        
                                        # 获取学生信息
                                        student_info = next((s for s in self.db.get_all_students() 
                                                        if s['student_id'] == student_id), None)
                                        
                                        if student_info:
                                            # 更新face_key为学生ID，便于跟踪
                                            student_face_key = f"student_{student_id}"
                                            
                                            # 如果之前是临时跟踪ID，现在更新为学生ID
                                            if face_key.startswith("track_") and student_face_key not in persistent_face_boxes:
                                                # 删除临时跟踪
                                                if face_key in persistent_face_boxes:
                                                    del persistent_face_boxes[face_key]
                                                face_key = student_face_key
                                            elif student_face_key in persistent_face_boxes:
                                                # 如果学生已经有框了，使用学生的框
                                                face_key = student_face_key
                                            
                                            # 显示学生姓名，不管是否已签到
                                            label_text = student_info['name']
                                            
                                            # 检查是否已经签到
                                            if self.db.has_signed_in(student_id, course_name, current_course['start_time']):
                                                # 已签到的学生，将其移到记录顶部
                                                move_student_to_top(student_id, student_info)
                                            else:
                                                # 检查是否在防重复时间窗口内
                                                if student_id in last_recognition_time:
                                                    time_diff = current_time - last_recognition_time[student_id]
                                                    if time_diff >= 2:  # 2秒后可以重新签到
                                                        current_recognitions.append({
                                                            'student_id': student_id,
                                                            'student_info': student_info,
                                                            'face_location': (top, right, bottom, left)
                                                        })
                                                else:
                                                    # 首次识别，可以签到
                                                    current_recognitions.append({
                                                        'student_id': student_id,
                                                        'student_info': student_info,
                                                        'face_location': (top, right, bottom, left)
                                                    })
                                    else:
                                        label_text = "未识别"
                                else:
                                    label_text = "人脸太小"
                                
                                # 更新或创建人脸框信息
                                persistent_face_boxes[face_key] = {
                                    'location': (top, right, bottom, left),
                                    'color': box_color,
                                    'label': label_text,
                                    'last_seen': current_time,
                                    'stable_count': persistent_face_boxes.get(face_key, {}).get('stable_count', 0) + 1
                                }
                        
                        # 清理超过2秒未检测到的人脸框
                        keys_to_remove = []
                        for face_key, face_info in persistent_face_boxes.items():
                            if current_time - face_info['last_seen'] > 2:
                                keys_to_remove.append(face_key)
                        
                        for key in keys_to_remove:
                            del persistent_face_boxes[key]
                        
                        # 处理本次识别到的所有学生签到
                        if current_recognitions:
                            success_count = 0
                            status_messages = []
                            
                            for recognition in current_recognitions:
                                student_id = recognition['student_id']
                                student_info = recognition['student_info']
                                
                                try:
                                    # 记录签到
                                    if self.db.record_attendance(student_id, course_name, current_course['start_time']):
                                        # 更新最后识别时间
                                        last_recognition_time[student_id] = current_time
                                        success_count += 1
                                        
                                        # 获取最新的签到记录
                                        latest_record = next((r for r in self.db.get_attendance_records() 
                                                            if r['student_id'] == student_id and 
                                                            r['course'] == course_name and
                                                            r['course_time'] == current_course['start_time']), None)
                                        
                                        if latest_record:
                                            status_text = latest_record['status']
                                            status_messages.append(f"{student_info['name']} - {status_text}")
                                            
                                            # 检查该学生是否已经在记录中
                                            existing_item = None
                                            for item in tree.get_children():
                                                values = tree.item(item)['values']
                                                if values[1] == student_id:  # 学号匹配
                                                    existing_item = item
                                                    break
                                            
                                            # 如果不存在，才添加到签到记录显示
                                            if not existing_item:
                                                tree.insert('', 'end', values=(
                                                    student_info['name'],
                                                    student_id,
                                                    latest_record['timestamp'].split()[1],
                                                    status_text
                                                ))
                                            
                                            # 更新统计信息
                                            update_stats()
                                            
                                except ValueError as e:
                                    status_messages.append(f"{student_info['name']} - 签到失败: {str(e)}")
                            
                            # 更新状态显示
                            if success_count > 0:
                                if success_count == 1:
                                    status_label.config(
                                        text=f"签到成功！\n{status_messages[0]}\n课程：{course_name}",
                                        foreground="green"
                                    )
                                else:
                                    status_label.config(
                                        text=f"多人签到成功！({success_count}人)\n" + "\n".join(status_messages[:3]) + 
                                             (f"\n还有{len(status_messages)-3}人..." if len(status_messages) > 3 else ""),
                                        foreground="green"
                                    )
                                attendance_window.bell()  # 播放提示音
                        else:
                            # 没有新的签到，显示检测状态
                            if face_locations:
                                # 检查是否有已识别的学生
                                recognized_students = []
                                for face_key, face_info in persistent_face_boxes.items():
                                    if face_key.startswith("student_") and face_info.get('stable_count', 0) >= 2:
                                        if face_info['label'] != "检测中..." and face_info['label'] != "未识别":
                                            recognized_students.append(face_info['label'])
                                
                                if recognized_students:
                                    status_label.config(
                                        text=f"实时检测到学生：\n{chr(10).join(recognized_students[:5])}" + 
                                             (f"\n还有{len(recognized_students)-5}人..." if len(recognized_students) > 5 else ""),
                                        foreground="blue"
                                    )
                                else:
                                    status_label.config(
                                        text=f"检测到 {len(face_locations)} 个人脸\n正在识别中...",
                                        foreground="blue"
                                    )
                            else:
                                if not persistent_face_boxes:
                                    status_label.config(text="等待检测人脸...", foreground="gray")
                    
                    # 绘制所有持久化的人脸框（每帧都绘制，保持稳定显示）
                    for face_key, face_info in persistent_face_boxes.items():
                        # 只绘制稳定的人脸框（检测到至少2次）
                        if face_info.get('stable_count', 0) >= 2:
                            top, right, bottom, left = face_info['location']
                            box_color = face_info['color']
                            label_text = face_info['label']
                            
                            # 绘制人脸框
                            cv2.rectangle(frame_rgb, (left, top), (right, bottom), box_color, 3)
                            
                            # 绘制标签背景
                            label_size = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)[0]
                            cv2.rectangle(frame_rgb, (left, top - 30), (left + label_size[0] + 10, top), box_color, -1)
                            
                            # 绘制标签文字
                            cv2.putText(frame_rgb, label_text, (left + 5, top - 8), 
                                      cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                    
                    update_frame.frame_count += 1
                    
                    # 调整显示大小并更新画面 - 根据窗口大小动态调整
                    try:
                        # 获取当前窗口大小
                        window_width = attendance_window.winfo_width()
                        window_height = attendance_window.winfo_height()
                        
                        # 计算合适的摄像头显示尺寸（窗口的60%宽度，40%高度）
                        display_width = min(800, max(400, int(window_width * 0.6)))
                        display_height = min(600, max(300, int(window_height * 0.4)))
                        
                        # 保持16:9的宽高比
                        if display_width / display_height > 16/9:
                            display_width = int(display_height * 16/9)
                        else:
                            display_height = int(display_width * 9/16)
                        
                        frame_rgb = cv2.resize(frame_rgb, (display_width, display_height))
                    except:
                        # 如果获取窗口大小失败，使用默认尺寸
                        frame_rgb = cv2.resize(frame_rgb, (800, 600))
                    
                    photo = PIL.ImageTk.PhotoImage(image=PIL.Image.fromarray(frame_rgb))
                    camera_label.configure(image=photo)
                    camera_label.image = photo
                    
                    # 继续更新
                    attendance_window.after(10, update_frame)
            except Exception as e:
                status_label.config(text=f"发生错误：{str(e)}", foreground="red")
                attendance_window.after(10, update_frame)
        
        # 启动摄像头
        try:
            camera_index = self.camera_manager.get_current_camera_index()
            cap = cv2.VideoCapture(camera_index)
            if not cap.isOpened():
                raise ValueError(f"无法打开摄像头 {camera_index}")
            update_frame()
        except Exception as e:
            messagebox.showerror("错误", f"摄像头初始化失败：{str(e)}\n请检查摄像头设置")
            attendance_window.destroy()
            return
        
        # 清理函数
        def on_closing():
            try:
                if cap.isOpened():
                    cap.release()
            except:
                pass
            attendance_window.destroy()
        
        attendance_window.protocol("WM_DELETE_WINDOW", on_closing)
        
    def clear_records(self):
        """清除签到记录"""
        try:
            # 获取选择的课程和日期
            course = self.course_var.get()
            date = self.date_var.get()
            
            if not date:
                messagebox.showwarning("警告", "请先选择日期")
                return
            
            # 构建确认消息
            if course == '所有课程':
                message = f"确定要清除{date}的所有签到记录吗？"
            else:
                message = f"确定要清除{course}在{date}的所有签到记录吗？"
            
            if messagebox.askyesno("确认清除", message):
                # 清除记录
                if course == '所有课程':
                    self.db.clear_attendance_records(date=date)
                else:
                    self.db.clear_attendance_records(course=course, date=date)
                
                messagebox.showinfo("成功", "签到记录已清除")
                self.refresh_stats()
                
        except Exception as e:
            messagebox.showerror("错误", f"清除记录失败：{str(e)}")
            print(f"清除记录时出错：{str(e)}")

    def run(self):
        # 运行主窗口的事件循环
        self.window.mainloop()

if __name__ == "__main__":
    app = FaceAttendanceSystem()
    app.run() 