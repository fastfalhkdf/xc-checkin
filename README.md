# xc-checkin · 课堂人脸识别签到系统

桌面端课堂签到工具：录入学生人脸 → 上课时摄像头实时识别 → 自动签到 → 考勤统计与导出。

## 技术栈

Python 3 · Tkinter（GUI）· OpenCV · face_recognition · NumPy · Pillow · openpyxl（Excel 导出）· tkcalendar

## 目录结构

```text
xc-checkin/
├── camera_config.json          摄像头选择配置（运行时自动读写，位于项目根目录）
├── data/                       运行数据（JSON 文件）
│   ├── students.json           学生数据（当前为示例数据）
│   ├── students.real.json      真实人脸数据，仅本地保留（已 gitignore，不上传）
│   ├── courses.json            课程与每周上课时间段
│   └── attendance.json         考勤记录
├── src/face_attendance/
│   ├── main.py                 界面与主流程（入口）
│   └── database.py             数据读写、人脸比对、考勤统计
├── requirements.txt
├── .gitignore
└── README.md
```

## 运行

```bash
pip install -r requirements.txt
python src/face_attendance/main.py
```

> `face_recognition` 依赖 dlib，Windows 下若编译失败，可先安装 CMake 与 Visual Studio Build Tools，或直接使用预编译 wheel。

数据文件与摄像头配置的路径都基于脚本所在位置解析，**在任意工作目录下运行都可以**，不依赖当前路径。

## 功能

- 学生管理：录入、查看、删除，人脸特征保存为 128 维向量
- 课程管理：课程名称与每周上课时间段
- 实时签到：摄像头预览 + 人脸比对，同一节课重复签到自动去重
- 考勤统计：按课程、按日期查询与汇总，导出 Excel
- 摄像头设置：自动检测可用摄像头，可切换默认设备

## 数据说明

仓库中的 `data/students.json` 为示例数据（张三 / 李四，假学号 + 随机特征向量）。真实采集的人脸数据保存在 `data/students.real.json`，该文件已被 `.gitignore` 排除，**不会上传到 GitHub**。
