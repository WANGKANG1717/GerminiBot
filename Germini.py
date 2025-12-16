import re
from urllib import response
from WkSelenium import WkSelenium
from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.common.by import By
from WkLog import log
import os
import time
import pyperclip

# 浏览器调试配置参数
remote_debugging_port = 61717
user_data_dir = r"C:\selenium"


class Germini(WkSelenium):
    # 脚本信息配置
    APP_INFO = {
        "name": "WkSelenium",
        "end_time": "2025-12-16 00:00:00",
        "note": "欢迎使用",
        "date": "2025-12-16",
        "author": "WANGKANG",
        "email": "1686617586@qq.com",
        "brief": "Germini对话脚本",
    }

    def __init__(self):
        """初始化Germini类，设置目标URL"""
        self.url = "https://aistudio.google.com/app/prompts/new_chat"
        super().__init__()

    def actions(self):
        """主要执行流程"""
        log.info("正在启动浏览器中...")
        # 启动带有调试端口的Edge浏览器
        os.system(f'start msedge --remote-debugging-port={remote_debugging_port} --user-data-dir="{user_data_dir}"')
        options = Options()
        # 连接到已启动的浏览器实例
        options.add_experimental_option("debuggerAddress", f"127.0.0.1:{remote_debugging_port}")
        self.driver = webdriver.Edge(options=options)
        self.driver.get(self.url)
        self.driver.implicitly_wait(5)

        # 提示用户手动登录
        self.alert("请手动登录germini")
        # 等待页面加载完成
        self.wait_util_web_load_complete()
        time.sleep(2)
        # 开启临时聊天模式（无痕模式）
        self.open_tmp_chat_mode()
        self.alert(f"登录成功，点击确定开始使用(临时对话模式状态已经开启！)")

        # 执行5轮对话测试
        for i in range(5):
            log.info(f"开始第{i+1}轮对话")
            self.go_playground()  # 进入playground页面
            resp = self.send_msg_to_germini("帮我写一首关于春天的诗歌，要求押韵，100字以内")
            print(f"-----第{i+1}次对话结果-----")
            print(resp)

    def send_msg_to_germini(self, msg):
        """向Gemini发送消息并获取响应"""
        # 确保临时聊天模式已开启
        while not self.check_tmp_chat_mode_status():
            log.info("临时聊天模式未开启，正在尝试开启...")
            self.open_tmp_chat_mode()
            time.sleep(1)

        log.info(f"发送消息: {msg}")
        self.write_msg(msg)  # 输入消息
        time.sleep(1)
        self.click_send_btn()  # 点击发送按钮
        time.sleep(2)

        # 等待响应完成
        log.info("等待Gemini响应...")
        while True:
            if self.judge_response_complete():
                log.info("响应完成，继续处理...")
                time.sleep(2)
                break
        response = self.get_chat_resp()  # 获取响应内容
        log.info("成功获取响应内容")
        return response

    def wait_util_web_load_complete(self):
        """等待页面加载完成"""
        self.wait_find_element_by_xpath("//ms-nav-items-v3-main/ms-nav-items-v3-playground")

    def get_playground_btn(self):
        """获取进入playground的按钮元素"""
        ele_playground_btn_xpath = "//ms-nav-items-v3-main/ms-nav-items-v3-playground"
        ele_playground_btn = self.find_element_by_xpath(ele_playground_btn_xpath)
        return ele_playground_btn

    def go_playground(self):
        """点击进入playground页面"""
        log.info("进入playground页面")
        ele_playground_btn = self.get_playground_btn()
        ele_playground_btn.click()

    def write_msg(self, msg):
        """在输入框中写入消息"""
        log.info("定位输入框并输入消息")
        ele_input = self.find_element_by_xpath("//ms-text-chunk/ms-autosize-textarea/textarea")
        ele_input.clear()
        ele_input.send_keys(msg)

    def click_send_btn(self):
        """点击发送按钮"""
        log.info("点击发送按钮")
        ele_send_btn = self.find_element_by_xpath("//ms-run-button/button")
        ele_send_btn.click()

    def get_run_btn(self):
        """获取运行按钮元素"""
        ele_run_btn_xpath = "//ms-run-button/button"
        ele_run_btn = self.find_element_by_xpath(ele_run_btn_xpath)
        return ele_run_btn

    def get_run_btn_status(self):
        """获取运行按钮状态"""
        ele_run_btn = self.get_run_btn()
        ele_run_btn_class = ele_run_btn.get_attribute("class")
        # 根据按钮class判断状态
        if "disabled" in ele_run_btn_class:
            return "disabled"
        elif "stoppable" in ele_run_btn_class:
            return "stoppable"
        else:
            return "enabled"

    def open_tmp_chat_mode(self):
        """开启临时聊天模式"""
        log.info("开启临时聊天模式")
        btn_tmp_chat_mode = self.find_element_by_xpath("//ms-toolbar//ms-incognito-mode-toggle/button")
        btn_tmp_chat_mode.click()

    def check_tmp_chat_mode_status(self):
        """检查临时聊天模式状态: True:开启, False:关闭"""
        btn_tmp_chat_mode = self.find_element_by_xpath("//ms-toolbar//ms-incognito-mode-toggle/button")
        btn_class = btn_tmp_chat_mode.get_attribute("class")
        if "ms-button-active" in btn_class:
            log.info("临时聊天模式已开启")
            return True
        else:
            log.info("临时聊天模式未开启")
            return False

    def judge_response_complete(self):
        """判断响应是否完成"""
        is_complete = self.get_run_btn_status() == "disabled"
        if is_complete:
            log.info("检测到响应已完成")
        return is_complete

    def get_chat_resp(self):
        """获取聊天响应内容（通过复制Markdown格式）"""
        log.info("准备获取聊天响应内容")
        # 显示操作菜单
        self.view_menu()
        time.sleep(1)
        # 点击复制为Markdown按钮
        self.click_copy_as_md_btn()
        time.sleep(1)
        # 从剪贴板获取内容
        clipboard_content = self.get_clipboard_text()
        log.info("成功从剪贴板获取响应内容")
        return clipboard_content

    def get_chat_resp_old(self):
        """旧版获取聊天响应方法（通过解析页面元素）"""
        chat_boxes = self.find_elements_by_xpath("//div[@class='chat-session-content']//ms-chat-turn[@class='ng-star-inserted']")

        response = []  # 存储对话

        for box in chat_boxes:
            # 提取文本内容
            text_boxes = box.find_elements(by=By.XPATH, value=".//ms-prompt-chunk[@class='text-chunk ng-star-inserted']//p[@class='ng-star-inserted']")
            resp_text = "\n".join([tb.text.strip() for tb in text_boxes])
            response.append(resp_text)

        return response

    def get_last_chat_resp(self):
        """获取最后一次聊天响应"""
        responses = self.get_chat_resp_old()
        if responses:
            return responses[-1]
        return ""

    def click_copy_as_md_btn(self):
        """点击复制为Markdown按钮"""
        log.info("点击复制为Markdown按钮")
        btn_copy_as_md_xpath = "//div[@class='mat-mdc-menu-content']//button"
        btn_copy_as_md = self.find_elements_by_xpath(btn_copy_as_md_xpath)[-1]
        btn_copy_as_md.click()  # 使用JS点击避免拦截

    def view_menu(self):
        """显示操作菜单"""
        log.info("显示操作菜单")
        self.set_view_menu_visible()  # 设置菜单可见
        btn_view_menu_xpath = "//ms-chat-turn-options/div/button"
        btn_view_menus = self.find_elements_by_xpath(btn_view_menu_xpath)
        # 点击最后一个菜单按钮
        self.click_element_by_js(btn_view_menus[-1])

    def get_clipboard_text(self):
        """获取剪贴板内容"""
        log.info("从剪贴板读取内容")
        return pyperclip.paste()

    def set_view_menu_visible(self):
        """通过CSS使菜单可见"""
        self.driver.execute_script(
            """
    // 1. 创建 style 标签
    const style = document.createElement('style');
    
    // 2. 使用 textContent 而不是 innerHTML，避开 TrustedHTML 限制
    style.textContent = `
        .actions.hover-or-edit {
            opacity: 1 !important;
            visibility: visible !important;
            display: flex !important;
        }
    `;
    
    // 3. 将样式插入页面
    document.head.appendChild(style);
                                   """
        )


# 启动应用程序
# app = WkSelenium("")
# app.run()
app = Germini()
app.run()
