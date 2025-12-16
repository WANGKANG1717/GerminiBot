import os
import time
import logging
import pyperclip
from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 配置参数
REMOTE_DEBUGGING_PORT = 61717
USER_DATA_DIR = r"C:\selenium"
EDGE_PATH = "msedge"  # 确保 msedge 在环境变量中，或者写绝对路径

class GeminiBot:
    def __init__(self):
        self.url = "https://aistudio.google.com/app/prompts/new_chat"
        self.driver = None
        self.wait = None

    def start_browser(self):
        """启动浏览器并连接"""
        logger.info("正在启动浏览器...")
        # 使用 os.popen 非阻塞启动，或者确保浏览器已经手动启动
        cmd = f'start {EDGE_PATH} --remote-debugging-port={REMOTE_DEBUGGING_PORT} --user-data-dir="{USER_DATA_DIR}"'
        os.system(cmd)
        
        options = Options()
        options.add_experimental_option("debuggerAddress", f"127.0.0.1:{REMOTE_DEBUGGING_PORT}")
        
        try:
            self.driver = webdriver.Edge(options=options)
            self.wait = WebDriverWait(self.driver, 20) # 全局设置最长等待20秒
            self.driver.get(self.url)
            logger.info("浏览器连接成功")
        except Exception as e:
            logger.error(f"连接浏览器失败，请检查端口是否被占用或浏览器是否启动: {e}")
            raise

    def run(self):
        """主执行流程"""
        try:
            self.start_browser()
            
            # 等待页面关键元素加载，判断是否登录
            logger.info("等待页面加载...")
            try:
                # 这里检查一个登录后才有的元素，例如头像或导航栏
                self.wait.until(EC.presence_of_element_located((By.TAG_NAME, "ms-nav-items-v3-main")))
            except TimeoutException:
                logger.warning("页面加载超时，请检查是否已登录。")
                input("请在浏览器中手动登录，登录完成后按回车键继续...")
            
            logger.info("登录检测通过")

            # 开启临时对话模式
            self.ensure_tmp_chat_mode()
            
            # 对话循环
            for i in range(5):
                logger.info(f"=== 开始第 {i+1} 轮对话 ===")
                prompt = "帮我写一首关于春天的诗歌，要求押韵，100字以内"
                
                # 确保在 Playground 页面 (AI Studio 默认就在这里，如果需要点击这里加逻辑)
                # self.go_playground() 
                
                response = self.send_msg_and_get_response(prompt)
                print(f"\n----- 第 {i+1} 次对话结果 -----\n{response}\n----------------------------\n")
                
                # 稍微休息一下，避免请求过快
                time.sleep(2)

        except Exception as e:
            logger.error(f"脚本运行出错: {e}")
        finally:
            # 调试模式下通常不关闭浏览器，保留 self.driver.quit() 供需要时使用
            logger.info("脚本运行结束")

    def ensure_tmp_chat_mode(self):
        """确保临时聊天模式已开启"""
        try:
            # 定位 Toggle 按钮
            toggle_xpath = "//ms-toolbar//ms-incognito-mode-toggle/button"
            btn = self.wait.until(EC.element_to_be_clickable((By.XPATH, toggle_xpath)))
            
            if "ms-button-active" not in btn.get_attribute("class"):
                logger.info("正在开启临时聊天模式...")
                btn.click()
                # 等待状态切换
                self.wait.until(lambda d: "ms-button-active" in d.find_element(By.XPATH, toggle_xpath).get_attribute("class"))
            else:
                logger.info("临时聊天模式已处于开启状态")
        except Exception as e:
            logger.warning(f"切换临时模式失败 (可能是UI变化): {e}")

    def send_msg_and_get_response(self, msg):
        """发送消息并等待回复"""
        # 1. 写入消息
        self.write_msg(msg)
        
        # 2. 点击发送
        self.click_send_btn()
        
        # 3. 等待响应完成
        self.wait_for_response_completion()
        
        # 4. 获取内容
        return self.get_chat_resp_via_clipboard()

    def write_msg(self, msg):
        """写入消息，处理可能的富文本框"""
        logger.info(f"输入消息: {msg}")
        xpath = "//ms-text-chunk/ms-autosize-textarea/textarea"
        textarea = self.wait.until(EC.presence_of_element_located((By.XPATH, xpath)))
        
        # 这种富文本框建议先点击再通过 JS 赋值，或者 send_keys
        textarea.click()
        textarea.clear()
        textarea.send_keys(msg) 
        time.sleep(0.5) # 稍微等待输入框状态更新

    def click_send_btn(self):
        """点击发送/运行按钮"""
        logger.info("点击发送按钮")
        # Run 按钮通常有 'run-button' 相关的标识
        xpath = "//ms-run-button/button"
        btn = self.wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
        btn.click()

    def wait_for_response_completion(self):
        """等待 Run 按钮从 'Stop' 状态变回 'Run' 状态，或等待特定加载指示器消失"""
        logger.info("等待 AI 响应...")
        xpath = "//ms-run-button/button"
        
        # 逻辑：当 AI 生成时，按钮通常会变成 "Stop" 或者被禁用 (disabled)
        # 我们等待按钮重新变为可点击 (enabled) 且不包含 'stoppable' 类
        def is_generation_complete(driver):
            try:
                btn = driver.find_element(By.XPATH, xpath)
                cls = btn.get_attribute("class")
                # 如果没有 disabled 且没有 stoppable，说明就绪
                return "disabled" not in cls and "stoppable" not in cls
            except:
                return False

        # 首先等待一下让它进入生成状态 (避免太快判断导致误判)
        time.sleep(1) 
        WebDriverWait(self.driver, 60).until(is_generation_complete)
        logger.info("响应完成")

    def get_chat_resp_via_clipboard(self):
        """通过复制 Markdown 功能获取内容"""
        logger.info("提取响应内容")
        
        # 1. 注入 CSS 确保菜单可见 (你的原始逻辑很好，保留)
        self.inject_css_force_visible()
        
        try:
            # 2. 点击最后一个对话的菜单按钮
            # 注意：AI Studio 对话是列表，我们需要最后一个 turn 的 options
            # 这里的 XPath 可能需要根据实际 DOM 结构微调，通常是最后一个 ms-chat-turn
            menu_btn_xpath = "(//ms-chat-turn-options//button)[last()]"
            menu_btn = self.wait.until(EC.element_to_be_clickable((By.XPATH, menu_btn_xpath)))
            # 使用 JS 点击防止被悬浮元素遮挡
            self.driver.execute_script("arguments[0].click();", menu_btn)
            
            # 3. 等待菜单弹出并点击 "Copy as Markdown"
            # Material Design 的菜单通常在 body 的 mat-mdc-menu-content 中
            copy_btn_xpath = "//div[contains(@class, 'mat-mdc-menu-content')]//button[.//span[contains(text(), 'Markdown')]]"
            copy_btn = self.wait.until(EC.element_to_be_clickable((By.XPATH, copy_btn_xpath)))
            copy_btn.click()
            
            # 4. 读取剪贴板
            time.sleep(0.5) # 等待剪贴板写入
            content = pyperclip.paste()
            return content
            
        except Exception as e:
            logger.error(f"获取回复失败: {e}")
            return "Error retrieving response"

    def inject_css_force_visible(self):
        """注入样式强制显示隐藏的操作按钮"""
        script = """
        const style = document.createElement('style');
        style.textContent = `
            .actions.hover-or-edit {
                opacity: 1 !important;
                visibility: visible !important;
                display: flex !important;
            }
        `;
        document.head.appendChild(style);
        """
        self.driver.execute_script(script)

if __name__ == "__main__":
    bot = GeminiBot()
    bot.run()
