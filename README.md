# Bilibili Comments Fetcher

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-blue" />
  <img src="https://img.shields.io/badge/Chrome-Cookie%20Required-orange" />
  <img src="https://img.shields.io/badge/Output-JSON-green" />
</p>

> 使用本机 Chrome Cookie 抓取 B 站视频评论（含子回复），输出简洁字段：uname、message、like、sub_replies

## 使用

安装依赖：

```bash
python3 -m pip install browser_cookie3
```

抓取评论：

```bash
python3 bilibili_comments.py 'https://www.bilibili.com/video/BV1ebfuBhERL/'
```

可选参数：

| 参数 | 说明 | 默认值 |
|------|------|--------|
| video | BV 号或视频链接 | 必填 |
| -o, --output | 输出文件名 | comments.json |
| --sleep | 请求间隔秒数 | 0.3 |
| --max-pages | 限制抓取页数 | 不限制 |
| --max-comments | 限制抓取评论数 | 不限制 |

## 示例

命令：

```bash
python3 bilibili_comments.py 'https://www.bilibili.com/video/BV1ebfuBhERL/' --max-pages 1 -o comments_sample.json
```

输出示例：

```json
{
  "bvid": "BV1ebfuBhERL",
  "count": 2,
  "replies": [
    {
      "like": 38,
      "uname": "用户A",
      "message": "这视频太棒了",
      "sub_replies": [
        {
          "like": 3,
          "uname": "用户B",
          "message": "确实很精彩",
          "sub_replies": []
        }
      ]
    },
    {
      "like": 12,
      "uname": "用户C",
      "message": "学到了",
      "sub_replies": []
    }
  ]
}
```

## 贡献
**欢迎贡献/欢迎提 Issue**

- fork 仓库并新建分支
- 修改代码并本地验证
- 提交 commit 并推送分支
- 发起 PR 并说明改动内容
