import re
import socket
import subprocess
import time
from urllib.parse import urlparse


def get_rtsp_redirect_chain(url, max_redirects=2, timeout=3):
    """只读取 RTSP DESCRIBE 的 302 响应头，不建立媒体流。"""
    redirects = []
    current_url = url

    for cseq in range(1, max_redirects + 1):
        parsed = urlparse(current_url)
        if parsed.scheme != "rtsp" or not parsed.hostname:
            break

        port = parsed.port or 554
        request = (
            f"DESCRIBE {current_url} RTSP/1.0\r\n"
            f"CSeq: {cseq}\r\n"
            "Accept: application/sdp\r\n"
            "User-Agent: iptvTool\r\n"
            "\r\n"
        ).encode("utf-8")

        try:
            with socket.create_connection(
                (parsed.hostname, port), timeout=timeout
            ) as sock:
                sock.settimeout(timeout)
                sock.sendall(request)
                response = b""
                while b"\r\n\r\n" not in response and len(response) < 65536:
                    chunk = sock.recv(4096)
                    if not chunk:
                        break
                    response += chunk
        except OSError:
            break

        headers = response.decode("iso-8859-1", errors="replace")
        status = re.match(r"RTSP/\d\.\d\s+(\d+)", headers)
        location = re.search(r"(?im)^Location:\s*(rtsp://\S+)\s*$", headers)
        if not status or status.group(1) not in {"301", "302"} or not location:
            break

        current_url = location.group(1)
        redirects.append(current_url)

    return redirects


def get_redirected_rtsp_url(url, retries=10, delay=3, timeout=5):
    """
    获取 RTSP 重定向地址（带重试）
    :param url: 原始 RTSP 地址
    :param retries: 最大重试次数
    :param delay: 每次重试间隔秒数
    :param timeout: ffprobe 命令超时时间（秒）
    :return: 重定向地址或 None
    """
    command = ["ffprobe", "-print_format", "json", "-i", url]

    for attempt in range(1, retries + 1):
        try:
            result = subprocess.run(
                command, capture_output=True, text=True, check=True, timeout=timeout
            )
            output = result.stderr
            match = re.search(r"Redirecting to (rtsp://[^\s]+Uni\.sdp)", output)
            if match:
                return match.group(1)
        except subprocess.TimeoutExpired:
            pass
        except subprocess.CalledProcessError:
            return None ## 403
        except Exception as e:
            pass

        if attempt < retries:
            time.sleep(delay)

    return None
