PROFILE = {'title': '青槐社·议事纪要条文引证',
 'direction': '多轮证据在议案改版后失效',
 'summary': '社区社团秘书处要依据会议通过的议案答复会费和会务问题。更改后旧引用应失效，财务委员会的讨论内容与公开条文分开。',
 'object': '社团议案段落、会议更正稿和受众级引用',
 'outcome': '绑定当前段落并可继续追问的纪要证据答复',
 'workflow': ['按会务词或议案号检索。', '用引用锁定同案的追问。', '按听众权限收窄片段。', '签发会议纠正。', '旧段落停止接受追问。']}

RECORDS = [{'kind': 'note',
  'id': 'MN-R1',
  'edition': 1,
  'part': 1,
  'motion': 'R-17',
  'subject': 'dues renewals',
  'answer': 'Renewal contributions are due in April.',
  'status': 'active',
  'visible_to': ['public']},
 {'kind': 'note',
  'id': 'MN-R2',
  'edition': 1,
  'part': 2,
  'motion': 'R-17',
  'subject': 'payment proof',
  'answer': 'Send the treasurer your reference.',
  'status': 'active',
  'visible_to': ['public']},
 {'kind': 'note',
  'id': 'MN-PRIV',
  'edition': 1,
  'part': 3,
  'motion': 'R-17',
  'subject': 'reserve threshold',
  'answer': 'Committee risk line.',
  'status': 'active',
  'visible_to': ['treasurer']},
 {'kind': 'note',
  'id': 'MN-L2',
  'edition': 1,
  'part': 1,
  'motion': 'L-22',
  'subject': 'city hall renewals',
  'answer': 'City leases renew in October.',
  'status': 'active',
  'visible_to': ['public']}]

POLICY = {'limit': 10}

OTHER_POLICY = {'limit': 6}

DEMOS = [({'motion': 'R-17', 'text': 'dues'}, 'MN-R1@1#1'),
 ({'text': 'payment', 'followup': 'MN-R1@1#1'}, 'MN-R2@1#2'),
 ({'text': 'renewals'}, None)]

COMMANDS = {'issue_amendment': '签发新版同段会议纪要。', 'withdraw_minute': '撤回已订正的会议段落且旧段不可回退。'}
