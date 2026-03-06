import os
import re
import argparse
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from collections import defaultdict

# IIS日志格式解析正则表达式 (W3C格式)
LOG_PATTERN = re.compile(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \S+ (\S+) (\S+) \S+ \d+ \S+ \S+ (.+?) (\d+) \S+ \S+ (\d+)')

def parse_log_file(log_file):
    """解析单个IIS日志文件"""
    file_stats = defaultdict(lambda: {'count': 0, 'size': 0, 'total_bytes': 0})
    
    with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            # 跳过注释行
            if line.startswith('#'):
                continue
                
            match = LOG_PATTERN.search(line)
            if match:
                method = match.group(1)
                file_path = match.group(2)
                user_agent = match.group(3)
                status = match.group(4)
                time_taken = match.group(5)
                
                # 统计文件出现次数
                file_stats[file_path]['count'] += 1
                # 总流量初始化为0，后续会根据文件大小和请求次数计算
                file_stats[file_path]['total_bytes'] = 0
    
    return file_stats

def get_file_size(file_path, base_dir):
    """获取文件系统中文件的大小"""
    full_path = os.path.join(base_dir, file_path.lstrip('/'))
    if os.path.exists(full_path) and os.path.isfile(full_path):
        return os.path.getsize(full_path)
    return 0

def analyze_logs(log_files, base_dir):
    """分析多个日志文件"""
    all_stats = defaultdict(lambda: {'count': 0, 'size': 0, 'total_bytes': 0})
    
    for log_file in log_files:
        print(f"分析文件: {log_file}")
        file_stats = parse_log_file(log_file)
        
        # 合并统计结果
        for file_path, stats in file_stats.items():
            all_stats[file_path]['count'] += stats['count']
            # 只获取一次文件大小
            if all_stats[file_path]['size'] == 0:
                all_stats[file_path]['size'] = get_file_size(file_path, base_dir)
            # 根据文件大小和请求次数计算总流量
            all_stats[file_path]['total_bytes'] = all_stats[file_path]['size'] * all_stats[file_path]['count']
    
    return all_stats

def main():
    parser = argparse.ArgumentParser(description='IIS日志分析工具')
    parser.add_argument('log_files', nargs='+', help='要分析的IIS日志文件路径')
    parser.add_argument('--base-dir', default='.', help='网站根目录路径，用于查询文件大小')
    args = parser.parse_args()
    
    # 分析日志文件
    stats = analyze_logs(args.log_files, args.base_dir)
    
    # 按总流量排序
    sorted_stats = sorted(stats.items(), key=lambda x: x[1]['total_bytes'], reverse=True)
    
    # 输出结果
    print("\n分析结果（按流量降序）:")
    print("-" * 80)
    print(f"{'文件路径':<50} {'请求次数':<10} {'文件大小(KB)':<12} {'总流量(KB)':<12}")
    print("-" * 80)
    
    for file_path, stats in sorted_stats:
        if stats['count'] > 0:
            file_size_kb = stats['size'] / 1024
            total_bytes_kb = stats['total_bytes'] / 1024
            print(f"{file_path:<50} {stats['count']:<10} {file_size_kb:<12.2f} {total_bytes_kb:<12.2f}")

class IISLogAnalyzerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("IIS日志分析工具")
        self.root.geometry("800x600")
        
        # 日志文件路径列表
        self.log_files = []
        # 网站根目录
        self.base_dir = "."
        
        # 创建主框架
        self.main_frame = ttk.Frame(root, padding="10")
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建左侧控制面板
        self.control_frame = ttk.LabelFrame(self.main_frame, text="控制面板", padding="10")
        self.control_frame.pack(fill=tk.X, pady=5)
        
        # 添加日志文件按钮
        self.add_file_btn = ttk.Button(self.control_frame, text="添加日志文件", command=self.add_log_files)
        self.add_file_btn.pack(side=tk.LEFT, padx=5)
        
        # 选择网站根目录按钮
        self.select_base_dir_btn = ttk.Button(self.control_frame, text="选择网站根目录", command=self.select_base_dir)
        self.select_base_dir_btn.pack(side=tk.LEFT, padx=5)
        
        # 开始分析按钮
        self.analyze_btn = ttk.Button(self.control_frame, text="开始分析", command=self.start_analysis)
        self.analyze_btn.pack(side=tk.LEFT, padx=5)
        
        # 显示已选择的文件
        self.files_frame = ttk.LabelFrame(self.main_frame, text="已选择的日志文件", padding="10")
        self.files_frame.pack(fill=tk.X, pady=5)
        
        self.files_listbox = tk.Listbox(self.files_frame, height=5)
        self.files_listbox.pack(fill=tk.X, expand=True)
        
        # 显示分析结果
        self.result_frame = ttk.LabelFrame(self.main_frame, text="分析结果", padding="10")
        self.result_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 创建结果表格
        columns = ("file_path", "count", "size", "total_bytes")
        self.tree = ttk.Treeview(self.result_frame, columns=columns, show="headings")
        
        # 设置列标题
        self.tree.heading("file_path", text="文件路径")
        self.tree.heading("count", text="请求次数")
        self.tree.heading("size", text="文件大小(KB)")
        self.tree.heading("total_bytes", text="总流量(MB)")
        
        # 设置列宽
        self.tree.column("file_path", width=400)
        self.tree.column("count", width=100, anchor=tk.CENTER)
        self.tree.column("size", width=120, anchor=tk.CENTER)
        self.tree.column("total_bytes", width=120, anchor=tk.CENTER)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(self.result_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        
    def add_log_files(self):
        """添加日志文件"""
        files = filedialog.askopenfilenames(
            title="选择IIS日志文件",
            filetypes=[("日志文件", "*.log"), ("所有文件", "*.*")]
        )
        
        for file in files:
            if file not in self.log_files:
                self.log_files.append(file)
                self.files_listbox.insert(tk.END, file)
    
    def select_base_dir(self):
        """选择网站根目录"""
        directory = filedialog.askdirectory(title="选择网站根目录")
        if directory:
            self.base_dir = directory
            messagebox.showinfo("提示", f"网站根目录已设置为: {directory}")
    
    def start_analysis(self):
        """开始分析日志"""
        if not self.log_files:
            messagebox.showwarning("警告", "请先添加日志文件")
            return
        
        try:
            # 清空结果表格
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            # 分析日志
            stats = analyze_logs(self.log_files, self.base_dir)
            
            # 按总流量排序
            sorted_stats = sorted(stats.items(), key=lambda x: x[1]['total_bytes'], reverse=True)
            
            # 填充结果表格
            for file_path, stat in sorted_stats:
                if stat['count'] > 0:
                    file_size_kb = stat['size'] / 1024
                    total_bytes_mb = stat['total_bytes'] / (1024 * 1024)
                    self.tree.insert("", tk.END, values=(file_path, stat['count'], f"{file_size_kb:.2f}", f"{total_bytes_mb:.2f}"))
            
            messagebox.showinfo("完成", "日志分析完成")
        except Exception as e:
            messagebox.showerror("错误", f"分析过程中出错: {str(e)}")

def main():
    parser = argparse.ArgumentParser(description='IIS日志分析工具')
    parser.add_argument('log_files', nargs='*', help='要分析的IIS日志文件路径')
    parser.add_argument('--base-dir', default='.', help='网站根目录路径，用于查询文件大小')
    parser.add_argument('--gui', action='store_true', help='使用图形界面')
    args = parser.parse_args()
    
    if args.gui or not args.log_files:
        # 启动GUI模式
        root = tk.Tk()
        app = IISLogAnalyzerGUI(root)
        root.mainloop()
    else:
        # 命令行模式
        stats = analyze_logs(args.log_files, args.base_dir)
        
        # 按总流量排序
        sorted_stats = sorted(stats.items(), key=lambda x: x[1]['total_bytes'], reverse=True)
        
        # 输出结果
        print("\n分析结果（按流量降序）:")
        print("-" * 80)
        print(f"{'文件路径':<50} {'请求次数':<10} {'文件大小(KB)':<12} {'总流量(MB)':<12}")
        print("-" * 80)
        
        for file_path, stats in sorted_stats:
            if stats['count'] > 0:
                file_size_kb = stats['size'] / 1024
                total_bytes_mb = stats['total_bytes'] / (1024 * 1024)
                print(f"{file_path:<50} {stats['count']:<10} {file_size_kb:<12.2f} {total_bytes_mb:<12.2f}")

if __name__ == "__main__":
    main()
