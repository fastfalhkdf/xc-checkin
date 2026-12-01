import json
import os
import numpy as np
import face_recognition
import time
from datetime import datetime, timedelta

class Database:
    def __init__(self):
        # 定位项目根目录下的 data 目录（src/face_attendance -> src -> 项目根目录）
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(os.path.dirname(current_dir))
        data_dir = os.path.join(project_root, 'data')

        self.students_file = os.path.join(data_dir, 'students.json')
        self.attendance_file = os.path.join(data_dir, 'attendance.json')
        self.courses_file = os.path.join(data_dir, 'courses.json')
        self._load_data()
    
    def _load_data(self):
        print(f"[DEBUG] 开始加载数据")
        print(f"[DEBUG] 学生文件路径: {self.students_file}")
        
        # 加载学生数据
        if os.path.exists(self.students_file):
            with open(self.students_file, 'r', encoding='utf-8') as f:
                self.students = json.load(f)
            print(f"[DEBUG] 加载了 {len(self.students)} 个学生")
        else:
            self.students = []
            print(f"[DEBUG] 学生文件不存在，初始化为空列表")
            
        # 加载签到记录
        if os.path.exists(self.attendance_file):
            with open(self.attendance_file, 'r', encoding='utf-8') as f:
                self.attendance = json.load(f)
            print(f"[DEBUG] 加载了 {len(self.attendance)} 条考勤记录")
        else:
            self.attendance = []
            print(f"[DEBUG] 考勤文件不存在，初始化为空列表")
            
        # 加载课程数据
        if os.path.exists(self.courses_file):
            with open(self.courses_file, 'r', encoding='utf-8') as f:
                self.courses = json.load(f)
            print(f"[DEBUG] 加载了 {len(self.courses)} 个课程")
        else:
            self.courses = []
            print(f"[DEBUG] 课程文件不存在，初始化为空列表")
    
    def _save_data(self):
        print(f"[DEBUG] 开始保存数据")
        print(f"[DEBUG] 准备保存 {len(self.students)} 个学生")
        print(f"[DEBUG] 准备保存 {len(self.attendance)} 条考勤记录")
        print(f"[DEBUG] 准备保存 {len(self.courses)} 个课程")
        
        try:
            # 保存学生数据
            with open(self.students_file, 'w', encoding='utf-8') as f:
                json.dump(self.students, f, ensure_ascii=False, indent=2)
            print(f"[DEBUG] 学生数据已保存到: {self.students_file}")
                
            # 保存签到记录
            with open(self.attendance_file, 'w', encoding='utf-8') as f:
                json.dump(self.attendance, f, ensure_ascii=False, indent=2)
            print(f"[DEBUG] 考勤数据已保存到: {self.attendance_file}")
                
            # 保存课程数据
            with open(self.courses_file, 'w', encoding='utf-8') as f:
                json.dump(self.courses, f, ensure_ascii=False, indent=2)
            print(f"[DEBUG] 课程数据已保存到: {self.courses_file}")
            
            print(f"[DEBUG] 所有数据保存完成")
            
        except Exception as e:
            print(f"[DEBUG] 保存数据时出错: {str(e)}")
            raise
    
    def add_student(self, name, student_id, face_encoding):
        # 检查学号是否已存在
        if any(s['student_id'] == student_id for s in self.students):
            raise ValueError('该学号已存在')
            
        # 将face_encoding转换为列表以便JSON序列化
        encoding_list = face_encoding.tolist()
        
        # 添加学生信息
        self.students.append({
            'name': name,
            'student_id': student_id,
            'face_encoding': encoding_list
        })
        
        # 保存数据
        self._save_data()
    
    def delete_student(self, student_id):
        """删除学生
        
        Args:
            student_id: 学生学号
            
        Returns:
            bool: 删除成功返回True，学生不存在返回False
        """
        print(f"[DEBUG] 尝试删除学生: '{student_id}' (类型: {type(student_id)})")
        print(f"[DEBUG] 删除前学生数量: {len(self.students)}")
        
        # 确保student_id是字符串类型
        student_id = str(student_id).strip()
        print(f"[DEBUG] 标准化后的学号: '{student_id}'")
        
        # 显示所有学生的学号进行对比
        print(f"[DEBUG] 当前所有学生学号:")
        for i, s in enumerate(self.students):
            s_id = str(s['student_id']).strip()
            print(f"  {i}: '{s_id}' (原始: '{s['student_id']}', 类型: {type(s['student_id'])}) - 匹配: {s_id == student_id}")
        
        # 查找要删除的学生
        student_index = None
        for i, s in enumerate(self.students):
            if str(s['student_id']).strip() == student_id:
                student_index = i
                break
        
        if student_index is None:
            print(f"[DEBUG] 学生不存在: '{student_id}'")
            print(f"[DEBUG] 可能的原因:")
            print(f"  1. 学号不匹配")
            print(f"  2. 数据类型不一致")
            print(f"  3. 包含隐藏字符")
            return False
        
        # 删除学生记录
        deleted_student = self.students.pop(student_index)
        print(f"[DEBUG] 已删除学生: {deleted_student['name']} ({deleted_student['student_id']})")
        print(f"[DEBUG] 删除后学生数量: {len(self.students)}")
        
        # 同时删除该学生的所有考勤记录
        original_attendance_count = len(self.attendance)
        self.attendance = [r for r in self.attendance if str(r['student_id']).strip() != student_id]
        deleted_attendance_count = original_attendance_count - len(self.attendance)
        print(f"[DEBUG] 删除了 {deleted_attendance_count} 条考勤记录")
        
        # 保存数据
        try:
            self._save_data()
            print(f"[DEBUG] 数据已保存到文件")
            print(f"[DEBUG] 学生文件路径: {self.students_file}")
            return True
        except Exception as e:
            print(f"[DEBUG] 保存数据时出错: {str(e)}")
            return False
    
    def get_student_by_id(self, student_id):
        """根据学号获取学生信息
        
        Args:
            student_id: 学生学号
            
        Returns:
            dict: 学生信息，如果不存在返回None
        """
        return next((s for s in self.students if s['student_id'] == student_id), None)
    
    def add_course(self, name, schedule):
        """
        添加课程，schedule格式为：
        [
            {
                "weekday": 1,  # 1-7 表示周一到周日
                "start_time": "08:00",
                "end_time": "09:40"
            },
            ...
        ]
        """
        # 检查课程名是否已存在
        if any(c['name'] == name for c in self.courses):
            raise ValueError('该课程已存在')
        
        # 验证时间格式
        for time_slot in schedule:
            if not (1 <= time_slot['weekday'] <= 7):
                raise ValueError('星期数必须在1-7之间')
            try:
                time.strptime(time_slot['start_time'], '%H:%M')
                time.strptime(time_slot['end_time'], '%H:%M')
            except ValueError:
                raise ValueError('时间格式必须为 HH:MM')
        
        # 添加课程信息
        self.courses.append({
            'name': name,
            'schedule': schedule
        })
        
        # 保存数据
        self._save_data()
    
    def delete_course(self, course_name):
        # 删除课程
        self.courses = [c for c in self.courses if c['name'] != course_name]
        # 保存数据
        self._save_data()
    
    def get_all_courses(self):
        return self.courses
    
    def get_current_course(self):
        """获取当前需要签到的课程"""
        try:
            now = time.strftime('%Y-%m-%d %H:%M:%S')
            today = now.split()[0]
            current_time = now.split()[1]
            
            # 获取所有课程
            courses = self.get_all_courses()
            
            # 获取当前是星期几
            current_timestamp = time.time()
            current_struct = time.localtime(current_timestamp)
            weekday = current_struct.tm_wday + 1
            
            # 查找当前时间对应的课程
            for course in courses:
                for slot in course['schedule']:
                    if slot['weekday'] == weekday:
                        try:
                            # 将时间转换为分钟数进行比较
                            current_hour, current_minute = map(int, current_time.split(':')[:2])
                            current_minutes = current_hour * 60 + current_minute
                            
                            start_hour, start_minute = map(int, slot['start_time'].split(':'))
                            start_minutes = start_hour * 60 + start_minute
                            
                            end_hour, end_minute = map(int, slot['end_time'].split(':'))
                            end_minutes = end_hour * 60 + end_minute
                            
                            if start_minutes <= current_minutes <= end_minutes:
                                return {
                                    'name': course['name'],
                                    'start_time': slot['start_time'],
                                    'end_time': slot['end_time']
                                }
                        except Exception as e:
                            print(f"时间比较错误：{str(e)}")
                            continue
            
            return None
        except Exception as e:
            print(f"获取当前课程时出错：{str(e)}")
            return None
    
    def get_all_students(self):
        return self.students
    
    def compare_faces(self, face_encoding):
        if not self.students:
            return []
            
        # 获取所有已注册的人脸编码
        known_encodings = [np.array(s['face_encoding']) for s in self.students]
        
        # 计算人脸距离
        face_distances = face_recognition.face_distance(known_encodings, face_encoding)
        
        # 设置置信度阈值（0.5是一个适中的阈值，适合多人识别）
        tolerance = 0.5
        
        # 找出所有距离小于阈值的人脸
        matches = []
        for i, distance in enumerate(face_distances):
            if distance <= tolerance:
                matches.append((i, distance))
        
        # 如果没有匹配的人脸，返回空列表
        if not matches:
            return []
            
        # 按距离排序，选择距离最小的人脸
        matches.sort(key=lambda x: x[1])
        best_match = matches[0]
        
        # 如果最佳匹配的距离大于0.45，说明匹配度不够高，返回空列表
        if best_match[1] > 0.45:
            return []
            
        # 返回匹配学生的学号
        return [self.students[best_match[0]]['student_id']]
    
    def record_attendance(self, student_id, course_name, course_time):
        """记录学生签到"""
        try:
            # 获取当前时间
            current_time = time.strftime('%Y-%m-%d %H:%M:%S')
            current_hour, current_minute = map(int, time.strftime('%H:%M').split(':'))
            current_minutes = current_hour * 60 + current_minute
            
            # 解析课程开始时间
            start_hour, start_minute = map(int, course_time.split(':'))
            start_minutes = start_hour * 60 + start_minute
            
            # 计算迟到时间（课程开始后5分钟）
            late_minutes = start_minutes + 5
            
            # 判断签到状态
            if current_minutes <= late_minutes:
                status = "已到"  # 课程开始5分钟内签到
            else:
                status = "迟到"  # 超过5分钟签到
            
            # 检查是否已经签到
            for record in self.attendance:
                if (record['student_id'] == student_id and 
                    record['course'] == course_name and 
                    record['course_time'] == course_time):
                    return False  # 已经签到过了
            
            # 添加签到记录
            attendance_record = {
                'student_id': student_id,
                'course': course_name,
                'course_time': course_time,
                'timestamp': current_time,
                'status': status
            }
            
            # 保存到数据库
            self.attendance.append(attendance_record)
            self._save_data()
            
            return True
            
        except Exception as e:
            print(f"记录签到时出错：{str(e)}")
            return False
    
    def get_attendance_records(self, course=None, date=None):
        records = self.attendance
        
        # 按课程筛选
        if course:
            records = [r for r in records if r['course'] == course]
            
        # 按日期筛选
        if date:
            records = [r for r in records if r['timestamp'].startswith(date)]
        
        return records
    
    def get_course_attendance_stats(self, course_name, date):
        """获取课程考勤统计信息"""
        try:
            # 获取课程信息
            course = next((c for c in self.get_all_courses() if c['name'] == course_name), None)
            if not course:
                return None
            
            # 获取所有学生
            students = self.get_all_students()
            if not students:
                return None
            
            # 获取考勤记录
            attendance_records = self.get_attendance_records(course=course_name, date=date)
            
            # 获取当前时间
            current_time = datetime.now()
            current_weekday = current_time.weekday() + 1
            
            # 如果指定了日期，使用指定日期的时间
            if date:
                try:
                    date_obj = datetime.strptime(date, '%Y-%m-%d')
                    current_time = current_time.replace(
                        year=date_obj.year,
                        month=date_obj.month,
                        day=date_obj.day
                    )
                except ValueError:
                    print(f"日期格式错误：{date}")
                    return None
            
            # 初始化统计数据
            stats = {
                'total_students': len(students),
                'present_count': 0,
                'late_count': 0,
                'not_present_count': 0,
                'attendance_rate': 0.0
            }
            
            # 遍历课程时间表
            for slot in course['schedule']:
                if slot['weekday'] != current_weekday:
                    continue
                
                # 解析课程开始和结束时间
                start_time = datetime.strptime(f"{date} {slot['start_time']}", '%Y-%m-%d %H:%M')
                end_time = datetime.strptime(f"{date} {slot['end_time']}", '%Y-%m-%d %H:%M')
                
                # 计算迟到时间（课程开始后5分钟）
                late_time = start_time + timedelta(minutes=5)
                
                # 统计考勤情况
                for student in students:
                    # 检查学生是否已经签到
                    student_records = [r for r in attendance_records if r['student_id'] == student['student_id']]
                    has_signed = False
                    
                    for record in student_records:
                        record_time = datetime.strptime(record['timestamp'], '%Y-%m-%d %H:%M:%S')
                        if start_time <= record_time <= end_time:
                            has_signed = True
                            if record_time <= late_time:
                                stats['present_count'] += 1
                            else:
                                stats['late_count'] += 1
                            break
                    
                    if not has_signed:
                        stats['not_present_count'] += 1
            
            # 计算出勤率
            total_attended = stats['present_count'] + stats['late_count']
            if stats['total_students'] > 0:
                stats['attendance_rate'] = (total_attended / stats['total_students']) * 100
            
            return stats
            
        except Exception as e:
            print(f"获取课程考勤统计信息时出错：{str(e)}")
            return None
    
    def get_attendance_summary(self, course=None, date=None):
        """获取考勤汇总信息"""
        try:
            if not course or not date:
                return []
            
            # 获取所有学生
            all_students = self.get_all_students()
            
            # 获取课程信息
            course_info = next((c for c in self.get_all_courses() if c['name'] == course), None)
            if not course_info:
                return []
            
            # 获取当天的考勤记录
            records = [r for r in self.attendance if r['course'] == course and r['timestamp'].startswith(date)]
            
            # 按时间段分组
            summaries = []
            for slot in course_info['schedule']:
                if slot['weekday'] != time.strptime(date, '%Y-%m-%d').tm_wday + 1:
                    continue
                
                # 计算迟到时间（课程开始后5分钟）
                start_hour, start_minute = map(int, slot['start_time'].split(':'))
                start_minutes = start_hour * 60 + start_minute
                late_minutes = start_minutes + 5
                
                # 获取这个时间段的记录
                slot_records = [r for r in records if r['course_time'] == slot['start_time']]
                
                # 初始化不同状态的记录
                status_records = {
                    '已到': [],
                    '迟到': [],
                    '未到': []
                }
                
                # 处理每个学生的考勤状态
                for student in all_students:
                    student_record = next((r for r in slot_records 
                                        if r['student_id'] == student['student_id']), None)
                    
                    if student_record:
                        # 获取签到时间
                        sign_time = datetime.strptime(student_record['timestamp'], '%Y-%m-%d %H:%M:%S')
                        sign_hour, sign_minute = sign_time.hour, sign_time.minute
                        sign_minutes = sign_hour * 60 + sign_minute
                        
                        # 更新签到状态
                        if sign_minutes <= late_minutes:
                            status = '已到'
                        else:
                            status = '迟到'
                        
                        # 添加到对应状态的列表中
                        status_records[status].append({
                            'name': student['name'],
                            'student_id': student['student_id'],
                            'timestamp': student_record['timestamp']
                        })
                    else:
                        # 未签到的学生
                        status_records['未到'].append({
                            'name': student['name'],
                            'student_id': student['student_id']
                        })
                
                summaries.append({
                    'start_time': slot['start_time'],
                    'end_time': slot['end_time'],
                    'records': status_records
                })
            
            return summaries
            
        except Exception as e:
            print(f"获取考勤汇总信息时出错：{str(e)}")
            return []
    
    def clear_attendance_records(self, course=None, date=None):
        """清除签到记录
        
        Args:
            course: 课程名称，如果指定则只清除该课程的记录
            date: 日期字符串（YYYY-MM-DD），如果指定则只清除该日期的记录
        """
        if course and date:
            self.attendance = [r for r in self.attendance 
                                if not (r['course'] == course and r['timestamp'].startswith(date))]
        elif course:
            self.attendance = [r for r in self.attendance if r['course'] != course]
        elif date:
            self.attendance = [r for r in self.attendance if not r['timestamp'].startswith(date)]
        else:
            self.attendance = []
        
        self._save_data()

    def has_signed_in(self, student_id, course, course_time):
        """检查学生是否已经签到
        
        Args:
            student_id: 学生学号
            course: 课程名称
            course_time: 课程时间
            
        Returns:
            bool: 如果学生已经签到返回True，否则返回False
        """
        # 获取当前日期
        current_date = time.strftime('%Y-%m-%d')
        
        # 检查是否有该学生的签到记录
        for record in self.attendance:
            if (record['student_id'] == student_id and 
                record['course'] == course and 
                record['course_time'] == course_time and
                record['timestamp'].startswith(current_date)):
                return True
        return False

    def update_course_schedule(self, course_name, new_schedule):
        """更新课程时间表
        
        Args:
            course_name: 课程名称
            new_schedule: 新的时间表，格式与add_course中的schedule相同
            
        Raises:
            ValueError: 当课程不存在或时间格式无效时
        """
        # 检查课程是否存在
        course_index = next((i for i, c in enumerate(self.courses) if c['name'] == course_name), None)
        if course_index is None:
            raise ValueError('课程不存在')
        
        # 验证时间格式
        for time_slot in new_schedule:
            if not (1 <= time_slot['weekday'] <= 7):
                raise ValueError('星期数必须在1-7之间')
            try:
                time.strptime(time_slot['start_time'], '%H:%M')
                time.strptime(time_slot['end_time'], '%H:%M')
            except ValueError:
                raise ValueError('时间格式必须为 HH:MM')
        
        # 更新课程时间表
        self.courses[course_index]['schedule'] = new_schedule
        self._save_data() 