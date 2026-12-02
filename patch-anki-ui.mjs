#!/usr/bin/env node
// 把「排序窗口」按钮注入 dsh-anki 客户端页面头部（幂等，可重复执行）。
// 插件升级会覆盖 client.js，升级后再跑一次本脚本即可。
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const MARKER = '/*anki-order-window*/';
const DEFAULT_PLUGIN = path.join(os.homedir(), '.dsh', 'profiles', 'desktop', 'node_modules', '@nanoshiki', 'dsh-anki');

const plugin = process.env.DSH_ANKI_PLUGIN || DEFAULT_PLUGIN;
const file = path.join(plugin, 'client.js');
if (!fs.existsSync(file)) {
  console.error(`找不到客户端文件：${file}`);
  process.exit(1);
}

let source = fs.readFileSync(file, 'utf8');
if (source.includes(MARKER)) {
  console.log('已经打过补丁，跳过。');
  process.exit(0);
}

const anchor = "h('div',{className:'anki-tools'},button('＋ '+t('quickAdd'),()=>changeTab('add'),{className:'dsh-anki-primary'}),";
if (!source.includes(anchor)) {
  console.error('没有找到注入点（client.js 结构可能已变化），未修改任何文件。');
  process.exit(2);
}

const injected =
  "h('div',{className:'anki-tools'}," +
  MARKER +
  "button('排序窗口',()=>{const url='http://127.0.0.1:8765/';if(window.open)window.open(url,'anki-order-window','width=1000,height=800');else location.href=url;},{className:'dsh-anki-primary'})," +
  "button('＋ '+t('quickAdd'),()=>changeTab('add'),{className:'dsh-anki-primary'}),";

const backup = `${file}.orig`;
if (!fs.existsSync(backup)) fs.copyFileSync(file, backup);

source = source.replace(anchor, injected);
fs.writeFileSync(file, source);
console.log(`已注入按钮：${file}`);
console.log(`原始文件备份：${backup}`);
