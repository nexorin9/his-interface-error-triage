# 示例数据说明

本目录包含用于测试和演示的示例日志数据，包含 HL7、XML 和 JSON 三种格式。

## 文件列表

| 文件 | 格式 | 错误类型数量 | 说明 |
|------|------|-------------|------|
| `sample_hl7.log` | HL7 v2.x | 13 | HL7 接口错误消息，包含 MSH 段 |
| `sample_xml.log` | XML | 12 | XML 格式接口日志，每个 `<InterfaceLog>` 为一条记录 |
| `sample_json.log` | JSON Lines | 12 | JSON Lines 格式，每行一条记录 |

## 错误类型覆盖

示例数据覆盖了以下常见 HIS 接口错误类型：

| 错误类型 | 错误代码 | 说明 |
|---------|---------|------|
| 连接超时 | ERR_TIMEOUT | 与目标系统连接超时 |
| 连接被拒绝 | ERR_CONN_REFUSED | 连接被远程主机拒绝 |
| 认证失败 | ERR_AUTH_FAILED | 身份认证失败 |
| 字段缺失 | ERR_MISSING_FIELD | 必填字段缺失 |
| 格式错误 | ERR_FORMAT_ERROR | 数据格式不正确 |
| 数据库连接池耗尽 | ERR_DB_POOL_EXHAUSTED | 数据库连接池达到上限 |
| HL7 解析错误 | ERR_HL7_PARSE | HL7 消息格式解析错误 |
| XML 解析错误 | ERR_XML_PARSE | XML 格式解析错误 |
| 网络不可达 | ERR_NETWORK_UNREACH | 网络路径不可达 |
| 服务未找到 | ERR_SERVICE_NOT_FOUND | 目标服务不存在 |
| 数据库死锁 | ERR_DB_DEADLOCK | 数据库事务死锁 |
| SOAP 错误 | ERR_SOAP_FAULT | SOAP 协议错误 |

## 格式说明

### HL7 v2.x 格式

HL7 消息使用 `|` 作为字段分隔符，`^` 作为组件分隔符。每条消息包含：

- **MSH 段**：消息头，包含源系统、目标系统、时间戳等
- **MSA 段**：消息确认（可选）
- **ERR 段**：错误信息（可选）

示例 MSH 段：
```
MSH|^~\&|LIS^检验系统^2.16.840.1.113883.3.100^ISO|HIS^医院信息系统^2.16.840.1.113883.3.100^ISO|20240115103015||ADT^A01|MSG001|P|2.5
```

关键字段：
- MSH-3：源系统
- MSH-4：目标系统
- MSH-7：时间戳
- MSH-9：消息类型

### XML 格式

每个 `<InterfaceLog>` 元素包含一条日志记录：

```xml
<?xml version="1.0" encoding="UTF-8"?>
<InterfaceLog>
  <timestamp>2024-01-15T10:00:00</timestamp>
  <sourceSystem>HIS</sourceSystem>
  <targetSystem>LIS</targetSystem>
  <errorCode>ERR_TIMEOUT</errorCode>
  <errorMessage>Connection timeout when connecting to LIS server after 30 seconds</errorMessage>
  <level>ERROR</level>
</InterfaceLog>
```

支持命名空间格式（如 `ns0:timestamp`）。

### JSON Lines 格式

每行一条 JSON 对象，支持以下字段：

```json
{"timestamp": "2024-01-15T10:00:00", "sourceSystem": "HIS", "targetSystem": "LIS", "errorCode": "ERR_TIMEOUT", "errorMessage": "Connection timeout", "level": "ERROR"}
```

支持的字段名（自动识别）：
- 时间戳：`timestamp`, `time`, `@timestamp`, `logTime`, `createTime`
- 源系统：`source`, `sourceSystem`, `sender`, `from`, `client`
- 目标系统：`target`, `targetSystem`, `receiver`, `to`, `server`
- 错误代码：`errorCode`, `code`, `errCode`, `statusCode`
- 错误消息：`errorMessage`, `message`, `msg`, `errMsg`, `description`

## 验证方法

可以使用项目提供的 CLI 工具验证示例数据：

```bash
# 分析 JSON 格式日志
python -m his_triage data/sample_json.log

# 分析 XML 格式日志
python -m his_triage data/sample_xml.log

# 分析 HL7 格式日志
python -m his_triage data/sample_hl7.log

# 使用 mock 模式分析（不需要真实 API key）
python -m his_triage data/sample_json.log --mock
```
