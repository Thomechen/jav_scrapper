import requests
from bs4 import BeautifulSoup
import os
import re

# 设置请求头，模拟浏览器访问
headers = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
}

def crawl_javbus(url):
    """爬取JavBus网页内容，返回标题、识别码和HTML内容"""
    try:
        # 发送GET请求
        response = requests.get(url, headers=headers, timeout=10)
        
        # 检查响应状态
        if response.status_code == 200:
            # 使用BeautifulSoup解析HTML内容
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 提取页面标题
            title = soup.title.text if soup.title else '无标题'
            
            # 提取识别码（段落1的内容）
            paragraphs = soup.find_all('p')
            identifier = ''
            if paragraphs and len(paragraphs) > 0:
                # 提取段落1中的识别码部分（假设格式为：識別碼: XXXX）
                paragraph_text = paragraphs[0].text.strip()
                if '識別碼:' in paragraph_text:
                    identifier = paragraph_text.split('識別碼:')[1].strip()
            
            # 查找包含"演员"的段落及其下一段内容
            actor_paragraph = ''
            next_paragraph = ''
            for i, p in enumerate(paragraphs):
                if '演員:' in p.text or '演员:' in p.text:
                    actor_paragraph = p.text.strip()
                    # 如果存在下一段，则获取下一段内容
                    if i + 1 < len(paragraphs):
                        next_paragraph = paragraphs[i + 1].text.strip()
                    break
            
            return title, identifier, response.text, actor_paragraph, next_paragraph
        else:
            print(f"请求失败，状态码: {response.status_code}")
            return None, None, None, '', ''
    except Exception as e:
        print(f"爬取过程中发生错误: {str(e)}")
        return None, None, None, '', ''

def extract_identifier_from_filename(filename):
    """从文件名中提取开头的识别码部分"""
    # 使用正则表达式提取类似SONE-273这样的识别码格式
    # 假设识别码格式为：大写字母+数字+连字符的组合
    match = re.match(r'^([A-Za-z0-9\-]+)', filename)
    if match:
        return match.group(1).upper()  # 转换为大写以保持一致性
    return None

def process_files_in_directory(directory_path):
    """处理目录中的所有文件，执行爬取和重命名操作"""
    if not os.path.exists(directory_path):
        print(f"目录不存在: {directory_path}")
        return
    
    # 遍历目录中的所有文件
    for filename in os.listdir(directory_path):
        # 构建完整的文件路径
        file_path = os.path.join(directory_path, filename)
        
        # 跳过目录，只处理文件
        if not os.path.isfile(file_path):
            continue
        
        # 跳过隐藏文件
        if filename.startswith('.'):
            continue
            
        print(f"\n处理文件: {filename}")
        
        # 提取文件名中的识别码
        identifier = extract_identifier_from_filename(filename)
        if not identifier:
            print(f"无法从文件名中提取识别码: {filename}")
            continue
        
        print(f"提取的识别码: {identifier}")
        
        # 构建完整的URL
        target_url = f"https://www.javbus.com/{identifier}"
        print(f"构建的URL: {target_url}")
        
        # 爬取网页内容
        title, page_identifier, html_content, actor_paragraph, next_paragraph = crawl_javbus(target_url)
        if not title or not page_identifier:
            print(f"爬取失败或无法提取网页信息: {target_url}")
            continue
        
        print(f"网页标题: {title}")
        print(f"网页识别码: {page_identifier}")
        
        # 打印演员信息及其下一段内容
        if actor_paragraph:
            # 合併演員信息及其下一段內容
            combined_actor_info = actor_paragraph.replace('演員:', '').replace('演员:', '').strip()
            if next_paragraph:
                combined_actor_info += ' ' + next_paragraph
            # 进一步清理演员名称，确保没有前导空格
            combined_actor_info = combined_actor_info.strip()
            print(f"演员信息: {combined_actor_info}")
        else:
            print("未找到演员信息")
        
        # 比较识别码是否一致（不区分大小写）
        if identifier.upper() == page_identifier.upper():
            print(f"识别码匹配成功: {identifier}")
            
            # 获取文件扩展名
            file_extension = os.path.splitext(filename)[1]
            
            # 使用网页标题作为新文件名的基础
            # 先从标题中提取识别码和实际标题
            clean_title = title
            # 移除标题中的网站名称和识别码
            if ' - JavBus' in title:
                clean_title = title.split(' - JavBus')[0].strip()
            # 确保标题包含识别码
            if identifier.upper() not in clean_title.upper():
                clean_title = f"{identifier} {clean_title}"
            
            # 清理标题中的特殊字符，避免文件系统问题
            clean_title = re.sub(r'[\\/:*?"<>|]', '', clean_title)
            # 限制标题长度
            clean_title = clean_title[:100] if len(clean_title) > 100 else clean_title
            
            # 构建新的文件名（使用网页标题）
            new_filename = f"{clean_title}{file_extension}"
            new_file_path = os.path.join(directory_path, new_filename)
            
            # 避免文件名冲突
            counter = 1
            while os.path.exists(new_file_path):
                new_filename = f"{clean_title}_{counter}{file_extension}"
                new_file_path = os.path.join(directory_path, new_filename)
                counter += 1
            
            # 为了保持代码兼容性，设置base_filename变量
            base_filename = clean_title
            
            try:
                # 重命名文件
                os.rename(file_path, new_file_path)
                print(f"文件重命名成功: {filename} -> {new_filename}")
                
                # 新增：创建演员文件夹并移动文件
                if combined_actor_info:
                    # 演员根目录
                    actress_root_dir = "/Volumes/Austin_sto/Adult/日本/女星/單人"
                    # 构建演员文件夹路径
                    actress_folder = os.path.join(actress_root_dir, combined_actor_info)
                    
                    # 检查演员文件夹是否存在，不存在则创建
                    if not os.path.exists(actress_folder):
                        os.makedirs(actress_folder)
                        print(f"创建演员文件夹成功: {actress_folder}")
                    
                    # 构建文件在演员文件夹中的新路径
                    new_location = os.path.join(actress_folder, new_filename)
                    
                    # 移动文件到演员文件夹
                    os.rename(new_file_path, new_location)
                    print(f"文件移动成功: {new_filename} -> {actress_folder}")
                else:
                    print("未找到演员信息，跳过文件归档操作")
                    
            except Exception as e:
                print(f"文件重命名或移动失败: {str(e)}")
        else:
            print(f"识别码不匹配: 文件名({identifier}) vs 网页({page_identifier})")

if __name__ == "__main__":
    # 设置要处理的目录路径
    target_directory = "/Volumes/Austin_sto/Adult/未整理"
    print(f"开始处理目录: {target_directory}")
    
    # 执行文件处理操作
    process_files_in_directory(target_directory)
    
    print("\n所有文件处理完成！")