export const closeups={
 stern:{title:'鹦鹉螺 · 双桨与尾流',desc:'从斜后方看两副桨叶反向旋转，水流从桨盘后方逐渐散开。',aim:[-51,-.45,0],eye:[-73.5,-5.9,3.1],fov:35,shadow:14},
 carrier:{title:'赤城 · 舰艏菊纹',desc:'近看菊纹的两层花瓣和弧形底座。',aim:[130.85,8.35,0],eye:[135.1,9.3,2.3],fov:29,shadow:4},
 haruna:{title:'榛名 · 塔式舰桥',desc:'迎风面的窗框、檐口和平台分布在不同高度。',aim:[28,28.6,0],eye:[48,33,17],fov:32,shadow:18},
 arashi:{title:'岚 · 前桅',desc:'成对的信号旗绳从横桁落向舰桥两侧。',aim:[18.7,16.5,-.7],eye:[32,18,-15],fov:33,shadow:12},
 nowaki:{title:'野分 · 艉端旗杆',desc:'艉端旗杆的斜撑落在甲板上，系索穿过杆顶。',aim:[-57.4,5.15,0],eye:[-62.1,6.6,-6.4],fov:34,shadow:6},
 northampton:{title:'北安普敦 · 信号甲板',desc:'沿横桁垂下的旗绳可以一直看到甲板上的系绳处。',aim:[23.5,23,0],eye:[41,25,-23],fov:37,shadow:16},
 hammann:{title:'哈曼 · 舰桥直梯',desc:'从前甲板沿外侧直梯可以登上舰桥平台。',aim:[15.18,7.4,-3.9],eye:[11.6,8.9,-9.8],fov:35,shadow:6},
 sub:{title:'鹦鹉螺 · 艏甲板',desc:'栏索接入相邻立柱，木铺板随艇艏收窄。',aim:[32,3.45,0],eye:[48,14,-8],fov:38,shadow:21},
 yorktown:{title:'约克城 · 甲板作业',desc:'舰岛旁的甲板班正在 SBD 起落架旁检查轮挡。',aim:[50.7,17.3,-5.7],eye:[55.3,19.7,-11.4],fov:33,shadow:8},
 yorktownIsland:{title:'约克城 · 舰岛与舰桥',desc:'从右舷看指挥室窗带、舰桥外侧平台和信号甲板的挡风板。',aim:[24,28,11.5],eye:[45,34,32],fov:40,shadow:32},
 yorktownCatwalk:{title:'约克城 · 右舷走道',desc:'沿飞行甲板边缘看舷外停机支架、栏杆与低一层的走道。',aim:[56,16,12.5],eye:[67,20,24],fov:38,shadow:16},
 yorktownAir:{title:'约克城 · 空中的无畏机群',desc:'两架 SBD-3 在海面上空平稳飞行。播放时镜头随它们移动。',aim:[0,0,0],eye:[54,19,72],fov:35,shadow:35},
 lst1Bow:{title:'LST-1 · 艏门与坡道',desc:'静态地展开双扇艏门，呈现坡道、宽阔的舱口和门侧铰链。',aim:[47,2.7,0],eye:[70,14,23],fov:38,shadow:30},
 lst1Stern:{title:'LST-1 · 艉部舰桥',desc:'从艉侧看窗带、舷梯、开敞的装载甲板和桅杆索具。',aim:[-33,5,0],eye:[-61,21,33],fov:36,shadow:37},
 forecastle:{title:'约克城 · 舰艏防护',desc:'飞行甲板下方的栏索挂着绑扎好的床垫，布面在绳下折出凹痕。',aim:[114.6,12,2.9],eye:[115.5,12.6,18.4],fov:27,shadow:10}
};

const departureDeck = {title:'约克城 · 起飞甲板', aim:[-23,16.7,0], eye:[-111,80,-118], fov:43};
export const modelLens = key => key === 'yorktown' ? departureDeck : closeups[key === 'ship' ? 'carrier' : key];
