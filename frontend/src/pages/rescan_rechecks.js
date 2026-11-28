        import {workspace} from '../workspace.js';

        const page = {
  "title": "月底返扫预约复算核验",
  "module": "返扫预约复算",
  "caption": "月底返扫预约复算核验单",
  "detail": "复核员用原样本重拟合当时的模型，把预计坏页数与留出偏差同原预测对账；旧单凭原凭证找回依据，找不齐即标缺证。复算中断恢复仍用开查时的依据，结论只出具一次。",
  "path": "/rescan_rechecks",
  "columns": [
    {"name": "code", "label": "核验单号"},
    {"name": "slot", "label": "返扫值班单"},
    {"name": "state", "label": "核验状态"},
    {"name": "token", "label": "复算任务凭证"},
    {"name": "checked_by", "label": "开查复核员"},
    {"name": "opened_at", "label": "开查时间"},
    {"name": "closed_at", "label": "结论时间"},
    {"name": "reconciliation", "label": "对账结论"}
  ],
  "layout": "split",
  "view": "table",
  "actions": [
    {
      "name": "open_recheck",
      "label": "开查复算",
      "path": "/rescan_rechecks/open-recheck",
      "fields": [
        {"name": "slot", "label": "返扫值班单号", "kind": "text", "initial": "RS-101"}
      ],
      "help": "冻结该单开查时的原样本与原预测，排队重拟合；原凭证找不齐的旧单直接标缺证。重复开查不会重复出具结论。",
      "roles": ["reviewer"],
      "success": "已登记复算"
    },
    {
      "name": "recover_recheck",
      "label": "中断恢复",
      "path": "/rescan_rechecks/recover-recheck",
      "fields": [
        {"name": "code", "label": "核验单号", "kind": "text", "initial": "RV-RS-101"}
      ],
      "help": "复算任务丢失或中断时按开查时冻结的依据重新排队，不换样本、不覆盖既有结论。",
      "roles": ["reviewer"],
      "success": "已恢复复算"
    },
    {
      "name": "collect_recheck",
      "label": "收取核验结论",
      "path": "/rescan_rechecks/collect-recheck",
      "fields": [
        {"name": "code", "label": "核验单号", "kind": "text", "initial": "RV-RS-101"},
        {"name": "token", "label": "复算任务凭证", "kind": "text", "initial": ""}
      ],
      "help": "按凭证收取重拟合结果，逐项对账预计坏页数与留出偏差，哪项对不上就标哪项；已出结论的单不再重复核验。",
      "roles": ["reviewer"],
      "success": "已出具结论"
    }
  ]
};

        export const {title} = page;
        export const key = "rescan_rechecks";
        export async function render(root, role) {
          await workspace(root, role, page);
        }
