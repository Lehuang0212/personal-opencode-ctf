# AI 安全题的本地验证边界

## Isolation Forest 数据伪造

先识别特征维度、金额阈值、去重和原记录黑名单。生成候选应保留边际分布与协方差结构，可使用正常样本凸组合或小噪声。使用多组 contamination、max_samples 和随机种子做鲁棒性验证。

本地 surrogate 全部判 normal 只能证明候选策略有效，不等于官方模型通过。线上提交还需满足 CSV 表头、EOF、总额及服务端去重规则。

## XGBoost 后门与 UBJSON

`.pth` 可能是 XGBoost UBJSON 而非 PyTorch pickle。解析器需遵守大端序与 typed array。`binary:logistic` 的 `base_score` 是概率，计算 margin 时使用 `logit(base_score)`，不能直接相加。

分别验证正常集误报、欺诈集漏报、触发样本和对照样本。阈值扫描可定位后门边界。NaN 绕过等替代路线必须实际运行模型验证，不能仅凭通用现象宣称成立。
