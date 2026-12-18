const vscode = require('vscode');
const {window:win,workspace:ws,commands,TreeItem,TreeItemCollapsibleState:state,Uri}=vscode;

exports.activate = async ctx => {
  try {
    await start(ctx);
  } catch (error) {
    console.error('Yulduz navigator:',error);
    await win.showErrorMessage('Yulduz Bank Patterns: '+error.message);
  }
};

async function start(ctx) {
  const root=ws.workspaceFolders?.find(f=>f.name==='Yulduz-Bank')?.uri
    ?? Uri.joinPath(ctx.extensionUri,'..','..','..');
  const doc=await ws.openTextDocument(Uri.joinPath(root,'PATTERNS.md'));
  const groups=[],items=[];
  for (const line of doc.getText().split(/\r?\n/)) {
    if (/^## Slide [78] /.test(line)) {
      const group=new TreeItem(line.slice(3), state.Expanded);
      group.children=[];groups.push(group);
    }
    if (!/^\| \d+\./.test(line)) continue;
    const links=[...line.matchAll(/\[([^\]]+)\]\((app\/[a-z0-9_\/]+\.py)#L(\d+)\)/g)];
    if(links.length!==2) continue;
    const summary=line.split('|')[2].trim();
    const make=([,label,path,num],main)=>{
      const item=new TreeItem(label,main?state.Collapsed:state.None);
      item.tooltip=summary+'\n'+path+' · Line '+num;
      item.iconPath=new vscode.ThemeIcon(main?'symbol-class':'go-to-file');
      item.command={command:'yulduz.openCode',title:'Open source',arguments:[path,Number(num)]};
      return item;
    };
    const item=make(links[0],true);
    item.children=[make(links[1],false)];
    groups.at(-1).children.push(item); items.push(item);
  }
  if(items.length!==10) return win.showErrorMessage('Check the ten pattern links in PATTERNS.md.');
  const view=win.createTreeView('yulduz.patterns',{treeDataProvider:{
    getTreeItem:node=>node,getChildren:node=>node?node.children||[]:groups
  }});
  async function openCode(path,num) {
    if (!/^app\/[a-z0-9_\/]+\.py$/.test(path)) return;
    const source=await ws.openTextDocument(Uri.joinPath(root,path));
    const range=source.lineAt(num-1).range;
    const editor=await win.showTextDocument(source,{viewColumn:vscode.ViewColumn.One,preview:true,preserveFocus:true,selection:range});
    editor.revealRange(range,vscode.TextEditorRevealType.InCenter);
  }
  async function focus(){
    await commands.executeCommand('workbench.view.extension.yulduz-bank');
    await commands.executeCommand('yulduz.patterns.focus');
  }
  ctx.subscriptions.push(view,commands.registerCommand('yulduz.openCode',openCode),commands.registerCommand('yulduz.showPatterns',focus));
  await openCode(...items[0].command.arguments);
  await focus();
  win.setStatusBarMessage('Yulduz Bank · 10 patterns ready',5000);
  console.log('Yulduz Bank pattern navigator ready');
};
