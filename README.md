# 备孕日历 · 每日推送

一个只服务「备孕」阶段的小应用：每天 07:30，推一张有图有内容的卡片——今天备孕第几天、该学点什么、吃什么、还有哪些检查没做、要避开什么。

- 开始备孕：**2026-12-06** ｜ 今天：**备孕第 1 天**
- 在线版本：<https://qirenjie-algo.github.io/pregnancy-daily/>

![今日卡片](docs/preview-today.png)

每周 7 张动物城风格的动态配图轮换，徽章里是一颗种子 🌱：

![动态配图](docs/animation-demo.gif)

> 说明：这是从旧版「孕期日历」整体重写的新版本，**没有孕周、预产期、产检日程、40 周时间轴**，所有内容围绕备孕重新组织。

---

## 1. 功能一览

| 能力 | 说明 |
| --- | --- |
| 每日推送 | 每天 07:30 推到企业微信 / 微信 / iPhone / Telegram |
| 备孕天数 | 从 `start_date` 起每天累加，记录坚持了多久 |
| 科普小课堂 | 16 节备孕须知 + 6 节怀孕知识，每天一节轮流讲 |
| 每日饮食 | 三餐三点 + 重点营养素 + 忌口 + 补剂参考 |
| 备孕清单 | 15 项检查（女方/男方/双方）+ 10 条待办，每天抽几条提醒 |
| 安全提醒 | 每天一条备孕安全注意事项 |
| 小技巧 | 每天两条实操技巧（吃、睡、行、情绪） |
| 周期提示 | 填了 `last_period` 就显示周期第几天、易孕期、排卵日 |
| 往期回顾 | 每一期都保留，可前后翻看 |
| 离线可看 | PWA，添加主屏幕后断网也能看最近内容 |
| 云端运行 | GitHub Actions 每天自动跑，电脑关机也能推 |

---

## 2. 快速开始

需要 Python 3.8+，**不需要 pip install**。

```bash
cd pregnancy-daily
python app.py check      # 自检：备孕天数、今日内容
python app.py serve      # 手机网页 http://127.0.0.1:8787
```

手机连同一 Wi-Fi，打开终端里打印的 `http://192.168.x.x:8787`。

```bash
python app.py today            # 终端打印今日推送
python app.py push --dry-run   # 预览推送内容
python app.py push             # 正式推送
python app.py assets --force   # 重新生成 7 张动态配图（需 Pillow）
python app.py export --out site # 导出整站，可部署 Pages
```

---

## 3. 推送通道

编辑 `config.json` 的 `channels`，把要用的通道 `enabled` 改成 `true` 并填凭证。

| 通道 | 适合 | 需要什么 |
| --- | --- | --- |
| `wecom` | 企业微信群机器人 | Webhook |
| `serverchan` | 微信服务号（方糖） | SendKey |
| `pushplus` | 微信推送 | Token |
| `bark` | iPhone 原生通知 | Key |
| `telegram` | Telegram | Bot Token + Chat ID |
| `dingtalk` / `feishu` | 钉钉 / 飞书群机器人 | Webhook |
| `webhook` | 自建服务 | 一个能收 JSON 的 URL |

```json
{ "name": "备孕·企业微信", "type": "wecom", "enabled": true, "webhook": "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx" }
```

企业微信的 markdown 不支持图片，程序会自动**先发一张配图、再发文字**；文字超过 4096 字节会自动拆成多条（带 1/2 标记）。

---

## 4. 电脑关机也能推

| 跑在哪 | 关机 | 说明 |
| --- | --- | --- |
| 本机 `daemon` / 任务计划 | ❌ | 需要电脑开机 |
| **GitHub Actions + Pages** | ✅ | 已配好，每天 UTC 23:30 = 北京 07:30 |
| Docker / NAS / VPS | ✅ | `docker compose up -d` |

云端工作流（`.github/workflows/daily-push.yml`）：生成当天静态站 → 部署 Pages → 推送卡片，链接指向 Pages。

---

## 5. 内容体系

### 5.1 科普小课堂（22 节）

- **备孕须知 16 节**：孕前检查、叶酸、排卵期、同房频率、体重、烟酒咖啡、男性备孕、慢性病用药、疫苗、口腔、环境、月经不调/多囊、高龄、心理、就医时机、备孕饮食
- **怀孕知识 6 节**：早孕反应、孕期体重、数胎动、孕期营养、产检时间表、运动与睡眠
- 排课规则：备孕课为主，每 4 天插入一节怀孕知识

### 5.2 每日饮食

6 套菜单按日期轮换，固定三餐三点，重点是叶酸、铁、锌、优质蛋白、碘；附忌口清单和补剂参考。

### 5.3 备孕清单

`data/checklist.json`：15 项检查按「女方 / 男方 / 双方」分组，另有 10 条待办；首页每天抽 3 项检查 + 2 条待办，完整版在 `/checklist`。

### 5.4 安全提醒与小技巧

`data/tips.json`：12 条安全提醒 + 18 条小技巧，每天轮换。

### 5.5 周期与易孕期（可选）

在 `config.json` 填：

```json
{ "last_period": "2026-12-01", "cycle_length": 28 }
```

就会显示「周期第 15 天 · 易孕期（第 9~15 天）」这样的提示；不填则只显示备孕天数。

---

## 6. 自定义

| 文件 | 内容 |
| --- | --- |
| `data/classroom.json` | 22 节科普课（标题、引入、4 个要点、小贴士） |
| `data/meals.json` | 6 套备孕菜单、忌口、补剂 |
| `data/checklist.json` | 检查项目与待办 |
| `data/tips.json` | 安全提醒与小技巧 |

`config.json` 字段：`start_date`、`last_period`、`cycle_length`、`push_time`、`port`、`base_url`、`height_cm`、`pre_weight_kg`、`push_image`、`channels`。

---

## 7. 目录结构

```
pregnancy-daily/
├─ app.py                  # serve / push / daemon / preview / assets / export
├─ config.json             # 你的配置（含推送密钥，不要提交）
├─ pregnancy/
│  ├─ preconception.py     # 备孕天数、周期、易孕期
│  ├─ content.py           # 每日卡片合成
│  ├─ render.py            # 手机页面
│  ├─ assets.py            # 7 张动态配图
│  ├─ site.py              # 静态站导出
│  ├─ push.py              # 8 种推送通道
│  ├─ store.py             # 配置与推送日志
│  └─ visuals.py           # 配色与图标
├─ data/                   # 科普、饮食、清单、技巧
├─ web/assets/             # day-1~7 动图 + 缩略图
├─ deploy/                 # 任务计划、容器启动脚本
├─ tests/                  # 25 项测试
└─ docs/                   # 截图与动图
```

---

## 8. 测试

```bash
python -m unittest discover -s tests -v
```

覆盖：备孕天数、周期/易孕期、22 节课数据、6 套菜单、清单完整性、卡片合成、推送分片、HTTP 路由（首页 / 往期 / 详情 / 清单 / 素材 / 404）、静态导出相对路径。

---

## 9. 常见问题

**Q：为什么没有孕周和预产期了？**
这一版只做备孕，孕周相关内容已全部移除。

**Q：往期怎么只有一天？**
备孕从 2026-12-06 开始记录，往期从这一天起累积。

**Q：推送时间能改吗？**
改 `config.json` 的 `push_time`；云端改工作流里的 cron（UTC = 北京时间 − 8 小时）。

**Q：图片在微信里不动？**
微信里显示静态首帧，点开链接进网页就能看到循环动画。

**Q：数据会上传吗？**
不会，全部在本地；只有你配置的推送通道会收到内容。

---

## 10. 免责声明

内容为备孕健康科普，**不能替代医生诊断**。有月经异常、不孕、慢性病用药等问题，请到生殖医学科或妇科就诊。
