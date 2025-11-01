import tkinter as tk
from tkinter import filedialog, messagebox
import sys
import os
import zipfile
import tempfile


# --- 核心功能 ---
def hide_zip_in_image(image_file, zip_file, output_file):
    """
    将一个压缩文件拼接到一个图片文件后面，生成一个新的图片文件。
    返回一个 (bool, str) 元组，表示 (是否成功, 消息)
    """
    try:
        with open(image_file, 'rb') as f_image:
            image_data = f_image.read()
        with open(zip_file, 'rb') as f_zip:
            zip_data = f_zip.read()
        with open(output_file, 'wb') as f_output:
            f_output.write(image_data)
            f_output.write(zip_data)

        return True, f"成功！\n已保存为: {output_file}"
    except FileNotFoundError as e:
        return False, f"错误：找不到文件 {e.filename}"
    except Exception as e:
        return False, f"发生错误：{e}"


# --- GUI 应用程序 ---

class StegApp:
    def __init__(self, root):
        self.root = root
        self.root.title("文件隐藏工具 (图片+任意文件)")  # 标题更新
        self.root.geometry("600x250")

        self.image_path = tk.StringVar()
        self.hidden_file_path = tk.StringVar()  # --- 变量名修改 ---

        # --- 1. 图片文件选择 ---
        tk.Label(root, text="选择图片文件:", font=('Arial', 12)).grid(
            row=0, column=0, padx=10, pady=15, sticky="e")
        self.img_entry = tk.Entry(root, textvariable=self.image_path, width=50, state='readonly')
        self.img_entry.grid(row=0, column=1, padx=10, pady=15)
        tk.Button(root, text="浏览...", command=self.browse_image).grid(
            row=0, column=2, padx=10, pady=15)

        # --- 2. 要隐藏的文件选择 ---
        tk.Label(root, text="选择要隐藏的文件:", font=('Arial', 12)).grid(  # --- 标签文本修改 ---
            row=1, column=0, padx=10, pady=15, sticky="e")
        self.zip_entry = tk.Entry(root, textvariable=self.hidden_file_path, width=50, state='readonly')  # --- 变量修改 ---
        self.zip_entry.grid(row=1, column=1, padx=10, pady=15)
        tk.Button(root, text="浏览...", command=self.browse_hidden_file).grid(  # --- 函数名修改 ---
            row=1, column=2, padx=10, pady=15)

        # --- 3. 确认按钮 ---
        self.merge_button = tk.Button(
            root, text="开始隐藏", font=('Arial', 14, 'bold'),  # --- 按钮文本修改 ---
            bg="#4CAF50", fg="white", command=self.perform_merge)
        self.merge_button.grid(row=2, column=0, columnspan=3, pady=25, ipadx=20, ipady=10)

        # --- 4. 状态标签 ---
        self.status_var = tk.StringVar()
        tk.Label(root, textvariable=self.status_var, fg="blue", font=('Arial', 10)).grid(
            row=3, column=0, columnspan=3)

    def browse_image(self):
        path = filedialog.askopenfilename(
            title="选择一个图片文件",
            filetypes=[("图片文件", "*.jpg *.jpeg *.png *.bmp"), ("所有文件", "*.*")])
        if path:
            self.image_path.set(path)

    def browse_hidden_file(self):  # --- 函数名修改 ---
        """打开文件对话框选择任意要隐藏的文件"""
        path = filedialog.askopenfilename(
            title="选择要隐藏的文件 (将自动压缩)",
            filetypes=[("所有文件", "*.*")])  # --- 文件类型修改 ---
        if path:
            self.hidden_file_path.set(path)

    def perform_merge(self):
        """执行合并操作"""
        img_file = self.image_path.get()
        original_hidden_file = self.hidden_file_path.get()  # --- 变量名修改 ---

        if not img_file or not original_hidden_file:
            messagebox.showerror("错误", "请必须同时选择一个图片文件和一个要隐藏的文件。")
            return

        # --- 新增：检查文件是否需要压缩 ---
        compressed_exts = ['.zip', '.rar', '.7z']
        _, file_ext = os.path.splitext(original_hidden_file)

        # 标记是否使用了临时文件，以便后续清理
        is_temp_file = False
        zip_path_to_use = original_hidden_file  # 默认使用原始文件路径

        try:
            if file_ext.lower() not in compressed_exts:
                # 弹窗询问用户是否要压缩
                ask_compress = messagebox.askyesno("提示",
                                                   "您选择的文件不是一个压缩包。\n\n是否要将其自动压缩为 .zip 文件后再隐藏？")

                if not ask_compress:
                    self.status_var.set("操作已取消。")
                    return

                # 创建一个临时文件来存放压缩包
                # delete=False 确保在 with 语句块结束后文件仍存在，由我们手动删除
                temp_zip = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
                zip_path_to_use = temp_zip.name
                is_temp_file = True

                self.status_var.set(f"正在压缩 {os.path.basename(original_hidden_file)} ...")
                self.root.update_idletasks()  # 强制更新UI

                # 执行压缩
                with zipfile.ZipFile(temp_zip, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
                    # arcname=... 确保压缩包内只保留文件名，而不是整个C:\Users\...的路径
                    zf.write(original_hidden_file, arcname=os.path.basename(original_hidden_file))

                temp_zip.close()  # 关闭临时文件句柄，以便 hide_zip_in_image 可以读取它
                self.status_var.set("压缩完成。请选择保存位置...")

            # --- 原有逻辑：询问保存位置 ---
            img_name, img_ext = os.path.splitext(os.path.basename(img_file))
            output_path = filedialog.asksaveasfilename(
                title="保存合并后的文件",
                initialfile=f"{img_name}_hidden{img_ext}",
                defaultextension=img_ext,
                filetypes=[("图片文件", f"*{img_ext}"), ("所有文件", "*.*")])

            if not output_path:
                self.status_var.set("操作已取消。")
                return

            # --- 执行合并 ---
            self.status_var.set("正在合并...")
            success, message = hide_zip_in_image(img_file, zip_path_to_use, output_path)

            if success:
                messagebox.showinfo("成功", message)
                self.status_var.set(message)
                self.image_path.set("")
                self.hidden_file_path.set("")
            else:
                messagebox.showerror("失败", message)
                self.status_var.set(message)

        except Exception as e:
            # 捕获压缩或合并过程中的任何异常
            messagebox.showerror("发生错误", f"处理文件时出错：{e}")
            self.status_var.set(f"错误：{e}")

        finally:
            # --- 新增：清理临时文件 ---
            if is_temp_file and os.path.exists(zip_path_to_use):
                try:
                    os.remove(zip_path_to_use)
                    print(f"临时文件 {zip_path_to_use} 已清理。")
                except OSError as e:
                    print(f"警告：无法删除临时文件 {zip_path_to_use}: {e}")


# --- 启动程序 ---
if __name__ == "__main__":
    main_root = tk.Tk()
    app = StegApp(main_root)
    main_root.mainloop()