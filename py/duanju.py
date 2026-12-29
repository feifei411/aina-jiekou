# -*- coding: utf-8 -*-
# 2026-12-30 速度优化：详情凑够线路先到先得（旧版固定等满7~10秒）、
# 单请求超时4->3.5秒、竞速封顶6->4秒、死接口30秒跳过、首页/详情缓存、
# B站超时缩短。功能与片单未动。
# 短剧大全 py 站源（热门短剧打头，豪门总裁/古装宫廷/甜宠/逆袭战神/
# 重生穿越/家庭年代/仙侠玄幻/漫剧）
# 按佬的格式写的：Spider 类 + 同步入口，影视壳直接用。
# 说明：分类按短剧题材重新组，数据走采集接口（十家竞速兜底，http 优先
# + 腾讯 DoH 解析 IP 直连绕拦截），不是某个原站照搬。题材标签接口基本是
# 空的，题材分类靠片名关键词构造并实测命中（悬疑命中太低，砍掉没做假的）。
# 内嵌静态片单快照每类 420 部：接口全挡时列表照样分页出、筛选能筛，
# 点详情再按片名去各家/B站匹配播放。播放多线路 + B站线 + 本地转发，
# 与已定版鬼片源同一套基础设施。60 部一页，pagecount 按总数算准。
import base64
import bz2
import json
import re
import socket
import ssl
import time
import zlib
from urllib.parse import quote, unquote, urljoin, urlparse

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

try:
    import requests
except Exception:
    requests = None

# 静态片单快照：{分类: [[片名,年份,地区,演员,备注,封面,类型,语言,导演,简介],...]}
_SNAP_B85 = (
    "LRx4!F+o`-Q&}-zus#BGXkYnY0C5NZ_&=l03cvT>dVl}_|NsC0|DWLEHV=Hj015yA000001`S%NW$*w101SWvKmZMZ0000000000000000N~&N000000000dzN(}s3IG&U02HdA6i16vl2yLbgKmd)OLeZ$H+{L}uXc2otqDCDOIU}x-2#;=6-5-GKnj&rZvY;)RtPQ|"
    "%~4*drAyp;>X)l9YHL)FOezpmROVzf*UMD}1fmF%5fmsMK98^$Jx1g(>e;Jx&U2M2I_)+zPMRs*JBqhXbyd5aRd*YT9kC(>2&77-A}WPd6MNHO4)D_oq>)rfDF~{NsEAP{B7%gGRZs*<ppd0fr5+9k4hc)9l&GLe5|BzFDiEnqN{B^Js-%*YRR9W5u;4fcRK02{f{`Lf"
    "5S2=)NJSKh5=u%crBsk8l?5p)!10`37DUj=B@`u9K@}=ekO)NzNhG9DR7wJsM2Q{`4(bY{+aiTZp+yRz3RJ49RY;Kp3W`NYh@eQSAt#4`_m347n<}bQs-&S5kfcFUs;HETLW-pTl`1HxC{P!NgB$?9*%43xDvGG0Qk7Jsl@x&b42Y7dDx`#!6iWCx^Y4S`N~9D~MMzYD"
    "N}?)?5hPVAk_wej0FZ$sib$m;Qj`>g6%i>V5mhQx0;nZPK_n$Ys)8UC2&qZ{DyX0Z3Y7{ds!>Q(eVP!JDuq;1R3!q0Nl+;uRY*h>RFHxY6;(wkA{9`jP!v>@q=Je{KmaHxRZ#*2h^17eC{ZO!K#?UvkSeN(Nh*O<5-3uHK@n1vRUs0j3R03#P@z>SP@q(=z5oCK2!Q|*"
    "9+Vw(>@Y#;kP-w`0Fk`h2m%llB7qS>(UK~u6cPXkg)$ichzcz-KqLk1GOF2~VZ_H&#p#gi2mvYxj+i}$AQeKWDuNLbiubp?&W#EY01$*r*w6rw0)azLjv>%w2wr0WtUxQEG;2U4JsALKWLB^ihC+x41ET_H0QUwELD7&R0l*3X0YIPt00BWo6+kEeDv41*0LH+mfB-0="
    "Kq`d-lm!X_AOI6=MFANwD4+@`sw4tHD2P&k01BWA0wk&`s-P$U0)R*WApigX02?qU1)#tH0)S9x!~&?G0000hY$yr>fC7LJq!Cdk0000000E!?0k>m70007j01Xg800huz00008(2#^^DWg%e(t3ac(jK7E>O4<UG|}n}Q`1ct1f^1``b_~000001FaQ7m000017!w0i"
    "06@}GQe{uoJx@>o(?AV04FCWD000000002f2qi%wNYNT#hJXf|3;_)RlR(e`f*66OA)$$Z0|-h<1S2HLk*Tv&WMmUl$eA@y%Ab`yYMWC)13&-+)Bt1*fDF_L5d;AQ1ONaNBSS`ph}24Yo{6SG>H|!knj-=?sj1>IsQ_r{2TMU~JteDJkZe+$3D(%CRZEoS`~u(~pU3|H"
    "_J70vZ~8yo|D~Vx-z7y5PZU*D<ch5dpv4Ly2rw83NC-dV|A;@*f6`R{b^oXPsDF9>O8@lg|LT9jsDHqp_y4AQhyNaaKKJ@R*nh~m+hb$@vA=)*$p2r8Gyki@A^%>dcm7*{clwK#1`vPmpZ|~k&-c7P>kW$k`zkpdoL!JZ{!;(+8f5=(|9mZf)`!?<|ITuiz7#txz1EU5"
    "UE}`H(r#s$G6r;pWFO@9g<pFlk&pN>Zq>Q(Q$E-9#8yZ8q|y@%jJgF_Z4Hpl^|4e%HlO$|(9<bn8zqliS2{b|K~Ug0qkSP3L6x%>ZGV-vE$ZWnm5lQC|0IY4@9w$5y<_}~fPh?Pfv^40WSBI6<)2ebn1mz#1OCWg%SMi6e~Xm%qh7ZMKP5<F4?7;{+*-o}{GA#ZXjvcR"
    "*yJi?JW<ckU<wy72<jMs@pjkwV-TYtMYY_qiZQLnUJy;GZHT)!wb-tVncHo?Lm@sEUkJH}h>E?T(U|M8(|-AbmR%RQ-qnnL;22`7GFZYc{8*fs6~G$$wW8>h`F&&=PS&Dh;99m{JeHU(3z_TISiIZt^}Sd5?Xe%N!LOuT<-emgn6uO!c?FA=4I}S(Xt>`V{zZlIGU0@B"
    "CI!HsLRxR)7j{_~;467U<|`?>v{jZ|agB8cpDBQ?1Ms#b;nldP6UyR(pwk`&1>o{BbPVsX)NLXOatE)0c@0Kap=q4BEzacac^%VZHok#Aap+Buet6Tm)dFjBr0|A*6exQ%xCh#Y!(jw9d~w$CWSiu5hz$YJkhO<HcS8dnvEN|0H<BJ;u{bg1SCVYGwHbuy_!5k*!Hs-F"
    "ddvpILcp=I<0FB1oUOSCpf}=f!hAtuBJjsCF>pIWFlObegOoI|T|T{XA0)OWs>=gJ5mw60A|~?Mytl<W>{vv(94zP!XDacIfwV=M_klEAWL`(R51TmyY>c>zTRZUI3>0`ANUX10h+b_nn6Z3Gf#PQobSJ(jIy;@xp1bcJ!<U<p)hAz&zm;=BLj;flY+vI5h=CD*puhkT"
    "Bi1U?7?uYx+UMr{_VQai!|hg~<5NN!x)@I{lySj{w?tz6p$_J;d>r%GgZz3=G$Qt^q4drrV??H2LH(d6#5V)V*TSBAx{DBtIWFbDyF0<?Z92%_B@Xjx%(l0%&FuYd<cD5yK#)qMjI?Xiu(es?wLO1k8!~^}V#=YeB=k>sEJK@b8~>~l4mj~e9p&f!V`7X0;$LeBHe|{z"
    "ubJlT{<j*ijG7QXR^X^Sw=&+ct77iR7O~Cdbp{qIa|&PAOzP%qsu82~6X&I-wb9G5Tb-NG6Jg<9mtfFLQL{^wBO?yW6GKPgti|lt5(95$2*xMI{<VwKa>0eU_#vw%*wXd+m%_-wb5CS=OWB&d9KyHg9#*TYy&J(IQ|u;3OjzDc0<oV1SnR2+IcD|KB2#mAg{rToL<4+*"
    "tY>;(2Xr=vXLKq~b85U7jr3KrhAQC2!A11($Jd5+jf1`Pvw0C@<gPrX7X|7m7xF%a5TSzB0jy(6PNqUHt>*?dI5vkngiji8H$@Id9B_q9&T4~0b3LoCeAnzSo0N73BCXsOQmD~pLe;t_tY;f2h#zASR|0e<@KyiY8?pu3)a?a2Bx5?n0?aAktmYrXVIKvJs00EL8~1-M"
    "+hwW*;$ZBqwW}bo(85}V<c`)xE3dt{S~*s|oL|vnow&7RdDh*-%l$o^^Qqm!4Om?lXBI5<v6hLc6|~ijZ1Rzf^U|CLV=^$U`!_J$osnUoW;XKNWKCZE5saf>s0Z|Kr+35K;0+ji4z%^9ki<DdFNgznOv#!seIQ%96zJ^?<6N`cieeS=_!s97&Ia*=tA%Q|yW7K&H6yPz"
    "1vw~hibf&B7PuH5W1*y6sVlo+Y*n56)0~dU(sXTNY2wG{uVUe4txv^7Y-R7V^TLsH)7{1$6TgEHb_m=OG#mz&#<6!@>bZ^0Q#%7OhAg>vou0ccVlg`5HMK#nfOUqNuTm|vQsy3o&Edh#zfI<G3cnSK!lz3!sp880tbJG*iy*LvIfV!Gc$&@2h7#>Iv_h?dMkv4|JrX}$"
    "!+E|KSs*oOAYBT#anWo`(Z=lEYVh#Sm&MH#yMoPZhlan5{z0-E8`?l=4x!t@_8X%X7Xj3SST7Q{u@YPjFo=g6o7ug|#zfkl5uRaSCJHxRhrP!H1GUTlBPhvojSh(d<h~WMn~p~1SHswb3yzAejRX8T%Xn66voO_vqqBzEX_@ixy>sKRhW`z521+J;GLg_=u|Q3#ECzMS"
    "ShUl-RfCq%s||OPp>_tS<ThD|Qcr}47;I;NY~6O95V;;ur+~mM3!7#0QzJ_voy@3BX`3<(<NBvIm5B=oq}NDrxf|v>`bF$2O7K`=PcIT+d#(EpmQ0FBad+>#h{k7{(P#@S6hyzIzmOWTv^jNwh=kai5YjI^tv7d!3K|8caMMCrlgYesF(1xol)qS!vSxW%#~^PdpKITa"
    "Y;DEv^J{6>GVe}5c<f!)<=msJc5k&Ki41hmst#i;y8}#5RU+5N%v{7<;fmOk15=XZ?5wsnSenSQ^MRRb?U^TnD(!I8aJ)3=%`DRfxefdnyY6&ZGoKXK^H>`z&8Z@fPj}a99@DPGLlrhKvhdBOHg8Bx=(p8@e~-qkTk|s?y#4j>V^;3Dhb@|)s@S(9+$kHo$vv5WC`jjS"
    "&l~WKw&Rx}Ie!Ye31rg^ys`3&HYEcaZMUhA!Y|S-($qs#Auf-~xv0{sD|a1CT%ALC-n!Ik(Mq>&yNO>%X9tTTYVlQV?E<+2GUEwyN*HvH&&W&?WOE>~>h`S}!!{N*20Zc}Bt&@d=T=?FqQs0Udatn((K9@HXP+xp%tnt?EBLa8u<cA5k%IiVb-`WKwI#JUj=JNS{SUbM"
    "PFb}<J$9Axdp4M7Kt8$gv9Epx#XrvDHrB=XIl|G!VIJeF%P*>!V7!~y_w>Q)?J`ZThC1wax64m|sk|>VP2EFtaS8W*iu=C}i@LQs>G?hu9v^mBC*Evca5JgwDCdRcGYvVP+{Qtv_$od6-}Mt-BZ<Dy-<B?(nriR9w#A285Lo%iqRMNHc0L-q;oz#vmhD@Y?OdJewvPuT"
    "r;UelH88PWCLY#3V}2GjYHl^fpIC168{um+pEkF`!@F2S+s9WnJ)-JQ#Ed!P<`H{EyBX(ja5|5D=oS&0?fsL(-o5huz^!iWo;`75w64tC%-d|@RXSP5n_9eA58L^JSr#mC#MXxTH>X4{Wv<SB6b!G@r_l7eHN?2?u=%NFPt*CJwEf(=Ueece(Rdt}UXM+@&D_Mb)4%Ub"
    "Dcgb8{r#mf9s!bdzZ3uSsf(>zkqfkT`z3o~z?!YNn5<jhGY5k*bX(Cim)wq&ulK@?3W-SP-l=7a$0JU=cKOXjfte!X_cYMjVKsEi$Ir$Yxw&%UA>)cT+>$7T28Y=2+bn49yIfFRMN?Qe9%nXbWDaosmh#c}hXcl;ahn-)=Z+C=%Q<m7b)1)x)`sYp`WsRFZTj&yS1($#"
    "RLtVBbJbEwYY2xGT$-^aTz5QCX6`MR-OZ)_@6i^)Zu6Jf6-D!A^XeVbdbg1>BwH)`Yi1d8u#K+!-L>HTb0jpR5+Dr%6s$s&Ae1#oDG<=0g$RT~w4w}12|_fAv??^x0MY<NQxJj?00^@H3Pd6Re~*7j2LG%9pj2p44CO_9SOMs17y7_1=fk2w9&dCY3>doFKGrY6f&3){"
    "<A4YCK%d!!Q2S&7{+JW#l_2k(y|N@DxX^`mAq(onfgi*5VIQTx4(8(U{38{#7ZU)8hQH&p7%EF1OaMiW<R3d02m)qGW^H;*NHMSWe0&v2BzAv~?dbZ|cW~;EL8omzyM2AvN6n-NG0vwH2sUI0h`HZ)t#GTP7F=^*iV`vyA|NlGa|8nGU;*vc5Rv9$NIYJSQ<>-ZUWd0>"
    "5SPoVs~+cd`^Uks00XIl1Oz5P0vdM38h|1M3b;8Z1bN}->YCjCBZ~*L!@@2qMh0JmDXifcOmdX~07ZUPdtH$HO#%ozd>lSqd0y868sFvle7kRPAlGOT4+{_&Pl`Z8?mrd<_4@rh5f68)3Gza}Y$5pM2k4PM1dpaf<e+>P$?#`Hf%`!OVD&T2+&o@is8Jqnb0IXJyu3wQ"
    "w3BHFlGTb{vrFA&rs`OicbA%QvNVj$8${W5BPHWz3}Efv;JDaSC=w{Jg2M8qx)yhAQ8Y9-M$uavNQ(~E4XbFOc9{{7j72Kcj$@;8oRNb_Ac!Ldo3y6owYYX$mxE!lMI%{Oj38~DH3<nIaiy6{0b79wxDGqJHyGFj!zy6N@R4fr5(~1a76HPjGaciW5hRdHGGoM>%-D-("
    "E!-C^1sl~yR8ERvTX&l?9qMC1(|4?k!Yqrsg9g+hi5fyjQUol-Xq$rAbyh`EKoSm=SeDT;0K`{lqX?o2(+C0C383vlBgF&*N;F9jh?5};RxMqKm=<EYc;;KTc&$<yWHwM^Ej!nM#8wp9VU(Vws96A(HD#bJj3JdqBShh&jk1Y^L#c+8Ar{6u!w$ev1fr~DFlyRh%#H-o"
    "NSF+bh#4a7W!O)4#u`>o#1O{XO9o16l5-@x3^GoYi3=oI3t*B+kqA2`p#&5i2BO(Po3tI_aG*&yZ)IKEw=*VQV~Y#i4TK7b(83OC*HjTC0tpyZlw415Wilo~T0}+y33;n7)RhE9NKD)qqPP&U2}KLqb)qP65D{RaQW%03LW+w>M($S3z0lf@jEd?|3@{<2MVrgaB<8hx"
    "%@AmjYV-!%xtjrd2$1Y6GL&W{Gf>8nwp)S_6ehsJAry^5G>BOQ)F1|s(i=krC=r1WZ3b$Qtu)Jp!&YoE0w5xZH)xzNS_q0nlc^BYG1+M+V7pfCo|a83WtVzDvW~+RQYL2RT~-rITfI=I5LTIsabn4m93++-S*vEEjWn7e(9IZ&Vq1`9hEag((sZa*pbi~0Fw)z@psZ{V"
    "@Z8(eV=^N)O|-y7SR_M8*67p}RfJL@6A;5oS6J;myYZ*LWYB5QU9rljuF=)YmuS@~T}h<7@>0=U?!b3I5z;7O778T7B20jeOtqJqVT)$54w4jM-7+Bv)maMCEP;iS6$NxH8HFSb5(U@~5*sY!T85Mk&9<G3LLyBI!D?w13`j#tDtng@k)WpLV9TroEZs|NWQ67<O<R(q"
    "#)}scRwdh&70{OycA&dq*$CQYf?`A$2AU4YTI)6)qaGWw(#3I0G}27c5S2)Vu!JEJtOBAL20ISZve+0!l46N4%gQawaiD=Dg4@y&AeNvZ0*fUDh)Chea7Ssk2$yh41>H(Ba>R!6<g_;-vJFR>TbYQ!ka<9aLnx9+1c+%8T1g^8D8N<3k*H%4fUdzf?2-d1QY03km<d=z"
    "5Q0${4T5csT^u@!Yet%((bOHSG|^qBsCaPeq~%RjP*7dm=;rD+JG0Vv8agoPCkdmiRoY|>I<-5|Zp=3=iy|cuSV?HdF$*Z5Y}K3*3@F(#8$_bwcSNOtt%(rSc$R}!ZnI=W3`=n9vZb+RT4l^=<OoP@h%G~fgJK{Gwsi%FAZS@hGD%NO+LqH8>n~kyp_WQyVWbEo9d2Yq"
    "VwI5+NF+mmh)EFHCfOw%O^di4ZL64(B!F>PwHZM-a;^}Wc&QPGO)P3{))k5nY=i_sGnSl5DX2nQS+{tIHALmC1r$b_utFj{lTr+YmYq<>>_(d;TT0y1cwOTqD%RawNi?*lffkTtkn0Jui7bH#mwAgwX$h8DqCq93VPG;wq(R+KEo&Qum`)}l2<Z|bX6>tiqKQRF;e;r#"
    "qVQOdKyn35#|sHjHEoj&ut0|zD4+?cYR(&m$_ygTG_2cXGiU~Av<@agA&`nGW2iwc(8q0@EQoEO$Tf`%DXeQzw_{M#iVeF&W26KqoNN+_Ap=&o6h&R43q)RyZWJ(7r}6&!`mg+OK!|BW65WDGw3yLF19S&80m|E$jF{G?)3w5Ro)OG&iP_^+a~z0`xz1w;9fMSyE<vMO"
    "rbu*?%ohwbR0W`=s-+53j)#aG<Q6Cl8x5WuUT_Q%h#A0VQy_5SbB{L$;B#=`>>Rfc;kY5d(DQSFuo1b%=Ej0~NyCpMIi$dBQbuvYa2(8W;O+`=)KeqC9GoZ)4-mu1;lq+~(+3VZ1Bs3Y2b_b1kZLD}WG)92juSj3;fc71Cm1=2BZEoJ4+A^`f|7)zlC+x!3UjGw2`D8N"
    ";=o8T#12#tW@!@P5Em3VRT~gUTxm`r&P57yGDijEmS>tLi1Ea)13?@><jImo;&VyDVA2N@i0KIA4+lwbP7q+g^FzZ+LL88o35rQ@R0!NiC3uE|lR)EACmhcV)TbexBgDiUaR~CU2wV$@6~xs8aAS=Ma#}PNk_6+JN##)T0u3NX8-nr}fGr4f5XTBZ<T%1J!+@L!2Z5TQ"
    "4hG~BM1VwB5+-P(2`P!HSSlEZAc;_-iWnja8m$ze4Kk{nT%?B+Nk<kaB50)wfYPLLSmJ2mP!Rx9&_Rh~j|Y+@xaS1pDG9kn!469%d2wDqX9RJ%NId5_yoD@G@!)btn7B^>IRQwK7}7vocrQ5|4m=<ZCo;U{k=o{qkt%bJ7g4Y@fu3;Sbt-fm>LfU$!-c~EKnUZ#C?Q|Z"
    "Dd+?d<AOq!kWdB{h;V|YkR1XD!XMMja1cf`(53_tgJ3}%3<x78B}4q*`bYpoN&fe5{6Dw;uMS<v0HXIEALV-Uu^A1skMy{43X+~|;}KXV8Vg{Cw#LOZ7}mtbgAmKG;{~D|Nkvm@3%172cGfD!Gi1><r&@}+B5IqM#jJ1ban%&H$fhl@7=szHrxapi6h?I=H4~wTHXVu7"
    "#&&~7G+K5xu}-9k*s>Xt4Q0m72D53#vx>$bmTj@BbVO1b4Xhf&CW0giD0bUzvS|$@YBXym*@}ROq9$`RnAU0wCQL;Wj5x6r;#R?c#iv6RvRW~U(_}F*Oa%?FR)TFr;)5EjWUFcoOz3o&s+7St$)^%%v9uZ}C_@vDWaSY<$*R!pnyMmA8cEx1g$5#T*UT3-h=Wm0TN^<}"
    "V2OyLEg7kzXsVMIDyMA{=Ek(_G=?oS+Xk@=#?B^YaTF1ZBvepg*rp(zuvAk~4w^`ZIMs@R2?>Kvf+{9TbP*-Y8D~Su<T?s%sBGaafTf76RT0(34nszEF*vJHRR)7wIB_)Au~QnvZ0VrR(IF8*i8RAo4Ko{O5i(L#6iK5PoN2_C$Wt|2Vs#qM#-=JYh8cp|k;FKymS%*Z"
    "C^T)T){{vvYe}jNALDLwFj8g<W}-B0mqsyaLu?vxhT5or*0BvbG?eO_y8)RvL!$hbIWTCdh_Q`OYZFc+Gc#4E6{8IhL=aB3p&*wMQZ~{^M8wQ7K?GDWMKF^=iVJNSClOfDqJ+jL7{+moxTMC!le0!KutXCuW4~7i@5-2xnIt2ul>ZAw%~4bl5LU)9Q-U=SK~AS&tdwk+"
    "whd^(1Y2m+RJ4XBDT8cQihN_7!H6o*VW@*(%oDY-5aVV7AT~B95sL(qRMn#vWXus%(FIXPgJ{N@qIRcSRfvM4Mx@xq5Ku%@jjcK;+Q!aI%|#JysFEaztr;y8n;0`@0@jEoj2eQ*!9zw2Y0MQcV`65CSb`>m+W=sgAPhl4q$zYoLy5#_iDn8+V9TP6SdhyaGc#&qRYhJH"
    "+}PQy#Vw7AqDjp`tP&W6(?n4b5>iwyhzW~EoKB`~wX9VYC8s#7V%CDAZKkxED-#<IOF@DNgJ#agbm*kfrZzg*e53!od6l3FK^TB3P?$<VAVC>Wi2$IX1ceYqfChpkDFQ}N8d_42NDxK=rD7n2LJ$QO29l{%fdNI35+M<#1_@~(h(v{8K^RH|X=q@OW>iQSMwEg9M4<$v"
    "Qh-V*Sp@)Oi3O#UCP`+An5CkGLIe@076cK60$?GSCZK|9fdphCL0VJ-DntT-VpSRfAWA~08d0JN2qXod0xD7j5rrvYr5XfaK^aO(2tp)92oOd9Xee407=}g!C`K7+RHB)Hhzb~np{WWA5BEUn0Te(#?gCIi5D(v!R1hNi#ryI8|BvUF@B8e3YlpD?{&4;BdCSm|Dlh#Z"
    "f8PxHc;Px94P{5mOxlm)rd+l1*Y>$<`@31~`+rxan;`wL{C@we#~1a>dqz*NyD-l8_6O+wi#*W&J{-*SyD0sxFG~vkf69R69h$MaFYRc5PAGN8=t94(6ASzwr(WaTY5TdCX*jLfoBA=K49P~NY{J|>;?=9pZkRK*ipI3@VuNk0x|L`AFn^d-%@pA8Km41Ngz(|t3vHvG"
    "D^7oLf6e}KLO<|-dQ1Hu=>|X2zxhra8G^>ZFBN|p2)(7uwzoJVGc9#<6VrFhbC1FY-f!5DaNUm^82f^??DlwHtkYt{FIHrTk|!MZyc^C39^ak$`fpUpfda+YF#^LRgK6BiM2HxJQsaB+D?x^&W0@DTMfzCvgdL9#!Vo6GIFjBP>f#m-y`CC_3r+f6S{_8K^)m;%-WzET"
    "Z*LpACLW&SXI=|TUfnzw*>l4u@+&;X`h04Gusk0I(kR7!e+=$uAvJ{?h;ChkMq*<{h<&#$@&g|(AZfvR3aL#$SinZ)VEGQ}L~!x*>lnj(&$MXap#y#19uXV&iP_^8k?MBufw{(*Ahnq}Y<4vHyX+mt@ph}-+G_iDUF;jgAo2HjiK@pGZ+e2xQdso!7`5Z$tXUo^?()Y%"
    "6<Dx`S_FiC9^4-r@Zbji2Ic%5Sj{v{7cXSPe;kJcfdm-J;gAvQH@7!$#5+UR7|XpFMq=S{`xqKlCu!HXJD#$^7Ba?2H`y7Kip|lS-eS_C2rUZ38DWh`2=NJ8sBPZ%6QafPB{}IQvk~x+cD2MIudA#~#o^uTdCND+@G}C?eP~Bg$bKBi)pJGPvw3k7VGiiIxGiQ3G`+sL"
    "VDPcD!rsy0zV^WoJmagf_6>|dA$~jWdj>J1Yp%`Z+m4eGXSEW9+uOmsfy*8kk{3<t6WOnFuxMalxD($6S_e;ipSItSv&+&-!*vGVmfXO%$KD;0-tBvIT-<H%wg+~gItm^>@bz;%IAiOY5YK0?yO0-}j%Fd|As983JSH+V*4@>Get<#f2Zrym@Ozkuo>w(LURQAP^9k$?"
    "Qsk-bcz7Rp;JrR}d^|8A6!J2jN5;<T8&||?ybuH+88N2A8|6^yCCQ3dTx~7SQ+q4H_H{)DW`;B^)0%=7CsFRJu`|&7M&##Quc-mTA531Gm8UlEvpPNmW7*oBu&XR*jb@Ar!bRE~xMmA{FDwfY&r52UA<<HKs6Bx$RlXh&L+cp(WAST3JA`daj5ZM-X#;+c8sRS%Uv6Pp"
    "GpY_dx0iwlBJg7F##dhqeTFDS`&Ml6c5!fgl!$HD1HGKe9q(D8bHi0=)W#^Vk;7PsXCPoCaO?Ja&4GgNuuMMDemb*|@je;j6?koiI>;**Ar?79JT}<zEaV*%1Wz6e>3sI{TF?;WrPBf#xer^!7*c3lsud<^zBlhn#c$HI+k)Sq%{mmpG-SNzx-4G}SJYfw7Cd+~C++hO"
    "hkHgaptSuSdzpkG=Ta43!H?Mwg0A76>+*<(H<yT6zR}h-0($u#(Dnu|SFegPd!<-iTOqFpv&+uL^WeIybDU>pW?&c!83Qjc$ex}8>q51&z}QGYKzQvP(c8D>g2#e>=1_arM0VeXSQ*$vonYS%821?87@Gj$%W!P1eb<bG>=)o{?Q;lud5k{LLMJ`My|f;So*wWvnGkNs"
    "Z4Ym%YSnuN7!Xx~aIwcNq=%yKarXgvK_R_)f)zJ88Q~|Y41<S(ejXto5{t_o8#4xb2<A}ABWP);J_>;jvBXB8)GoomtEQ&UogIVWSoDEzh%*NOU~9t8E*3KMC3+BWAW7*^Un~vqgJycVtUkqv!@$=VJvwkKM>1!HiJZ#L@Rl<#S+%-b!D~XwL}&zg(qk@eTiIeQ)K6ek"
    "JiASWL|`tM%HMU|wYD4rdoa|xBYeh-N?3yS4)DxG6M3HZNHZ?5cnR3@A(NI|@Z;`6-Yf?1YrPum?E^Wa*O0o=cV=fub_QPHvD@1S>v)j#@VX7{?_EM$HZP6M5^D6<XAtvKgyoxdGZ^DcU08O}bb(M@Ru)-HiNPcA?9XR+m>{}j@-o5B-ezZ2&8DQ`ryggwy9Nx7-N3mO"
    "34HT8M`84uMcB>12=5(?7Q8ckz?=)mdEGU>?@>>M_`12-MMcO#8`r~_v4N}>+5}E{fR<|ew}*y!jmIE9L&ELoL&{^`-RqlS1~_`sI^GP~>!`!pQ#ED@?0h=1On{BoU`tmpNnvx(T__IZ@uDL;2KzATV^)Hu`!BGa(uOO}z;A&Yfz!jC-hR2^z3&+!MKHV;mekW`4TUY0"
    "G+|AxVTA;SR7pz)r0x6FhYloT-NWx&DD>xx$ECM_Z{__#53gU^zlz8GHGj+ggRb>vV)gbfFuVaj_?vlyahE^UA>xq#ny>XMG{vVb#l>s7-Lo9pMz@T7*7)1u_UbpeCwfbBxDl-pw)<OHIBr3VtQN%aRT$${dQSH+J8B;6g9ht{m()J(heGl2nw;Wqm7XL~lvVSPqRcHm"
    "<BEu8)!w&7VI=t4;t>|^3q`u-lGNPx)2+U4F4m?U^@{GMbKA^~oMLY0O78hGKJZCs&y3DgL#vw;uHNc4Am$XWOEtP?QfXYIYdSuf<P^a+bS9U);!<gO5jANX=-IyCtCKx&J;B`c^T;ASY`G@4EHbHcYRGw#qCjHe`+cYf5k%Hq<u%7;HLh-CoZ3ZPaYQ>VMdWY1eoj<U"
    "G<N$b!#+`tYBeVhE!^olu5OrE)?C@4S66Jc1!Tv#XLo+3FCKbyyntP)YAHo+&lTFlmQhpA@M<%M_jwO0bIq#>>*KO94lK*0Oy<JgLG*MyZKCwgeUp@2%gge)s@8T)P+h5a?_X~;@Q`e2Hr&-JM)>TSGPvy8<--`h?dWzw+VgS4y<Z9MSR1|8?j9Sr-mUMjQup0O?DdsH"
    "Gh4m&t5tV5&7W2~T_xnM;?_~+&VzRi$zMd<rGgDNqG*GC@oO3S=)k5r&)9w%ZE`W~%Zec+qq&Kw2=<Ss+P0awLyf#zt+mHA8DfL49g~Sfj+{M{a;$B;tw{vlZs=LzRYFX2Pt2%b<!F5w(%KX4u6mETC|v398hehFt!G?p>#B@*FSV?WM62~X-ZE(qB6NmpMQcQ@49K-J"
    "x5_lS^R#WtI4UiNc-r!xS<_T_T#Q)Fm9pt}`}wHIA9V<DlvZ5TaW|4DFuQxMt46bS`l{LT3NCmTE>PrCqj#;$vgUBMxrN+nhdq_X@aJXRJLa_xi_SyH)#PumS4onv^PCGBF_NQ|vVNM!WI`6QiJ*-mtkt_-?<C(FysfY&dEASNtn3~NljCZnu_8~foj{sXnoiTD)^ml;"
    "D5uTH>d@QhThAlvThT*QyK3v5dXNk$b~|gX))i^nS~{a*S%@5KBgEUggw)QbwJP|@+NHpqDJr<p!i_!iX?@nPieI@dsSPBA8Jzi~yo%Dv=OFmla&^8!b0vbq>gi5v4LN6J1H8?vHuS|%y6ShYxp$>r+wZ6q#D&>4QG@N^DVFZ@Ahh$5^hFk<P8nHwx~JnOJE_`S)MM=J"
    "bX7#}4Z62|)6_QmE5=fx(|fKrR%C4r6czP(PsXnCjP2_aI{7tQeNJL?R3#LW3nICj#*#vF+lwt46*|NS)s7YKC3KKYH0iwWRQojX)7>jMWlCu#1J3y7Y8NION2S+z!F9LZc4Wh@<_o*blf{|yS>zgtcGB|2S!YI?Q|+EzH509ZYa)h4UbUD@;3wYn`x6j)jOM#Ldg-|s"
    ">mGWD!gO+kaTOd@skGAA;<^$8=xui?6Tw?8R-Xmn(_U?RXQXopzSkf`hrv5!iRE7Qx}sfZlBTp-G|>xdJXsE_w>j-DZjxrXZd6W4`n_Trp~PzUOfyA8JJZoecQe7q)X8^}7CVI~NxMhxEGCnwR(#!-GwLMxOxw7&u0|@<PctvAQ)$f<n(w4}YMT{HB-I>rc0E=D)pC?&"
    "*Kb1VOS*z$cI0Fy6o${J^`OEteU9k%HNCG^pN&0gh2yh@w{AY4sb=bR%c_3!r?y$vjiV9?mr1_X?~2t|H$;?kgS=jy?b1}zNKY4{7`4c$jjpZjcgH%13^x&q{NeMlZ#lSbOWL@7FrA?0x44NU8(iUN!71gcqMvrXbB0*SmO%4YNnGT#wmkM(Me285qs);Th!tIW&7mqh"
    "8U|S0!6|c5!$7lExzwp%x7)ZQo2e|ARm98r_I=?)zY~wxeTVLe`Eg~mCd+D*b3}R85{}yF^sU60rQd6Fgu_N_md9tO<i3KM@VR7(D$e|OB`x=`kzC`W1iL4Uxv_6e*QD&Lp0s7F(#+K|@sqaNo~j&bV#^OF&guAbwp{bO5@o?~P$8iV>M=BFt8RzV5l&3bKRMmKM)ex$"
    "L{&`dc!5&Sr$J^;?s>Lts=lLZ5>#9g=eUJ;Mag!ueY)dvEwb~fYm(Au16iZ?iH0fnt6OKzPat<y613{m6O~-K$2h6p=MI-!#IrmVWqTGCue({hj^`aU&Q79IX&q#VprC4Z%NS@LVB1@SSyq$NJ=Ct39wIihRQp}MzIG5QnWgG!?IEQ$&3UH1?<zTq9IRW>)MGOW?X4$W"
    "((X$xGD>f<a@%SmQL<T`@M;!!C(uSxT}N*3PL*rO7&Xaii=7}ieCDfhJ!;POl9z6M2pxAEO4>$;4y9T0QmG#He3pe;-(1rBHqe;b&|q36>2@kyZUI^9LGwX0#Ar>Ge%Bz<9lKjz4pkXR=EAch+?8x9%dG;s-zM;xMk4l$uPYP1+vR6AQN`u!WD%{IHyY`Vo5<eA((*P^"
    "nX0YDh_utOuBLM35V4sE-7|aPziQvFw|!#eQ>Ar!vzJtDJ0n|nz8NM}ElKysewt{<4Es#a8tigkJx%PSrrieU<aP|C-%H(s(iTA(^eWNYyOiruW=&bXxjyHSU6=0HJqpzeL<oOlyZ`{k1|M-eP2@@{t(J_%Vraw_ip8~~C5@eJ8*NKeYS@cyQw11}QbkKmG?<NQiem;?"
    "AV3f>K+7C`Y#`Hk=AGhad>%!1!o8ME!j#W+x46+B%e666wOEPf&e~sNYoX66at};*dZ#^ikIcKI%1hazN^3JQ7uGpMepxe^hb!junR|FS+)p&>RGYpRFm%#YSESLXqbSmiw6bX)mT2`T%aoH4%rB3p?==&o$lHlN?bocvfYldnv|GUEb+hQ$S%{-^3YZTW$3*|J<*yR-"
    "b|gNKVQJURZvp(nw8)9W9&#G4Ak-Ha*FkJ~W^)`fuos^`{3vG)-@`TG?{IRq!gwP?mg3ZV#nd4ZVERvlS)qEcgfrKM$QDD`*oWoz%r(1(egf|NGv83K?ae}MVDO^13gISizTx?}OqzZie3IL$=Y--6hxgi}&>DQ^KGbzXfUBu`Xw6CLx|6QXQ)2S5F@ma!$@xylsXI`Y"
    "$M(+x$uHPzlz~VnY-|GzIfs6bx2Ssg4GxE=%fsk<`O=y$xuf>!o4oOEi(@I_A;akPQ6R$G<~335OoGGty0H2Uyq<4%>$Ir6fV~Uac_xCk!L}Br25dw!S|DR$DLZ4S6wew<+i2RGo3PJkj5$96;Btm`pf&FKM^%9js$v=-D##e&3GgFB0`<dvH8&n1Ss_#yfU^J#G=N)_"
    "fdGRMfRVoD*_deZwew(-Gc(r`IpjNf72TH5Ck=-)kWp3`Q?}ORaBM$odA?`2b4$wE_8>23sYVrpQdb7wTa8_EwV=>Z#+FXAjlm+rCimYSZTjq#GgmY#axWI06UaJ|(t_Gz@MRGiHNizVqIbWQhU-yOI$R9=?hD}Ox+kzKW^E2P*C3HoRC|kk5#{+R#$!YwXd0u}xX0XT"
    "BhrH+v6H9SXJw#wi4~R@+?^b4Xtt<J5iFRHHj2zDut~%ShJc_QDAKwXl8|Xy0O^4?s>?Cs1{=-vqCyS~K#&$10VJ%@gEk2UHN2!D<q04PZyYy;miP`*MvMet#3GF(7U7m$DhVLU*y%!>VFX>yMe{C@AZ$RF4Fg$75UFTIHh|5Bnb;lsKxtOv7$Ha3^G;w;hpU~vPANzq"
    "d;kL%twu{sd&~{%w|2R`IHr5R#sC;mWOx7!OWO2DBdfB-6kPxhzW96qRHt)+rA!8tG%RzLDYQ0zknrn#Hw2HN!+o8-p<D=QT`=n9V@TH7dfSz_er3%+%+0@#I231eJo@{NQqtlw_}=zlzqESKmvuwiHjk7bQ7Y8T7Xp2Vy>Vtd*VkMWZG&K`QMe>Zy$ytk;b<aUvAz{3"
    "aKbgly4_AX)I<YmE)4;r5iKP#0@49M7=_y{3&{;Bq*9QEz!i4Z)4p3bsLMDlZTK-|5QxVKTQIO#utO8G8iN5wbKboBs{pGCSi_ls0z-sBP8V9*bl&B)g6$(cYg!7p(m>!nShrwS0qr~vkaT_a!4HQDbRx3*2HjjX2vaH?y?tkV#G6fFgI3Gl2eBE=?~%e$N97E@6i`mU"
    "!_d&yZ=0YUzRH6ISWH(xM#dneVJ1E3%Nn3S8}sekaCk=QL&Aw`9iCY*juchXX|TT4`$*wrRxjDO$nPq;`M;=^B5hcBaz52k)Y*H2UvgtTTfT?DLP>9KFMTcsP3=}ka=tGZk`|&PVy(rKN@v~nyyIchz@7I)caAAkSTKGKH_P7Bd*1qCWhfLZk8QS?OE`<8sVLxOnG-rz"
    "&ZZU;okSAG(%pdC5H^GbFHo*yY@C-#$O_ODuJU(!YVP<ynfUPhPp`jK4M+em(4m~DR-?>N9gHMq(hSKBUACKIx4|T%3ra$<oFo?-3O%obP?+yQ6*#f07(#e+ncsbBCJY~jy=CNH;kONZQ^*N{4{z2mwCQ*a;c9TwhGkpahH_GtKOPjyGngHb(a4O(yOBMg1&%EUDH$-M"
    "RasJok(qd!%7hyky?Pv1h(J7SWpTIH0$7ZkaeKMe(uj0z-zbfXzT_U6p6CJul#U4B75(!vedFA}t7Fx3JO(+AUbhWHdlBr6`wjv6DCHPD0#T_T`Wp~5SuX~zwz3w5mdAmpXI($n!P|}?Q1Jsn=ip#`KBD{KQjH_YISO*nhasQ?5YfpbX%fT`!9zgUA+hPK=e9Gxxzh@m"
    "V4qcEIH@dXLvA$$XxmmHJAKC4gZ!NO!K^jwdl1><pKUAW>9DiS37o&FX$Lm98d4HC#03TjMml3%^x<9?i({@4sIlRG>U+i{84ZK?(dN)%fU(9;au9k!U3XI*0(klwL1VVpbEWr3f`o9?d>+%~mt=vy3%PTiZYS<~!fCh5*g5xsnacaO+Z4k-2txFxM0wUd%j7B;ze0y="
    "5GC|k#KCrW=V$KA3&)ZAl-0U0qPqw%MkA1SW52vQ7PY!<@N(x#31D<N(5<dt<MDm*_hP;%gZTW@2B{X4HB5lPAhMANQ4k<N9P0{XzP&bZ&MSy7p}Q`bk%+a=3CHVD*8S;(EZ+7_pk{`(KBckEMIIuCQ?ENiJ$e(I8fZkJF-{jaeF_wY35LWT7q#KK6d~yB9{7ChH`e}~"
    "kYI-=UllO#j5`%_jvioC3xKY7RNrk6o~78|biWiM`&<&%CtcY~@NGF}CWzqkpGJiyoP&k<hppp|4o1t9<LG+GvF$>ik43OihJ$z+2o*~%pu_Gl3#LQWqjH-4QgzMXhgk56%6ZMRh!HlTcKb*R5Of@BS2=0!3m4FTJ=|%xVl6zpgBS5>W4Q^MVn*@3_(k@l$5leH^s=zr"
    "6kWLwkbPu8fcr(HA}(V~66{z?9YnEE`GZ!1y4i)=y)V5e#NLbFD?7-;zT*9ghlWhRvZW`29x!pCedagK#pqD%UbqSgy|(&icUb9e+8r?o(h}Vcrkc^@^<OmBD1?1M)iyLL50m4|aX>=Qkms3$@PUx@A;X7x(B!N{QIZJ6P(O87-f9Kb#HFbyPFXBSdF*>)x^|v{Sw?S$"
    "#66EU!uErp%NQe_delv3?YLw@9x79gR!Q#~;ny0RY$o5+S*9M{sTaF0`#wXGaA^H}AsWMK&$Z*N$bNbJ!@71NSPSes7mcVxX(X?nndT_En&ortjx_-(rEMEA$J@y+-5bZt;qI@W%MntA9rDwNpouRzZ>bmC2)*LKG4HhlVU4JVh0t#Wu)I36ZV1XQ8>3)@jAtGpzLgUX"
    "2UX`??WYaM!|dm^<_sU(Wi^}B5Y#$F^HT2kN6Svrte!f@y~>F71V;2wJ*#BR1nas@f*CV7%%V;?Bahi04#V2P+qX3OtS1HWzVS}`O{&<Hz&I{+7AogMQ}SpC%F!yUcg{V(Jol?8;RiLTkt7S{-0Y5rO%+Q}9O2(EhdJcl!3BF!QJovkIqxR>gH&-;B?*l5yw$n((SWfm"
    "81x0Eloq)JEhkOphDG$omMN}MS9(sF2TkZpLuQNyNlgU>8VaS+RGM_Bnsh00!bVFHP|!ClL^rM(Wf|J|#{2HgI8k$YHJ^!YM=Oc+sP}bGB-p%YoDeC)eKVTV>#@i;UBl~mKzZ+WmIqt1^>^@M@)FZ-T?o!6S5l;#*hY@fR7}tW+uAf`MdP`LiE}lF^J&ndZ7%&eSCEw`"
    "N0fQjkbKa``3bz%UhZhUe%CyUV8(mfo01$+8rroFFHpg;SfI7(oufK%NS^zT>2k*;6T}$-Mt6g}NtzaScLhaW?!*;?4my$$Tn@P1l(=Paw!Sc}bq*fmmn*74!xOTX6^{^M?aB?b;SY1gF893pP@$R>EU>%+A${LA30yc`yAG1(O6Ohe9QoVNNR}v}=xH^7AeQJ#e@ti}"
    "TXG*PJfe?C@%OYIH^@nm<Ry#`tzUN`V6k|ER6B4H&mCd4<_r*Vq7PC$5&Snv2t;~qk0WRa2A*+G$<al8q#GzpYIOTwb_N`$Gr>%W0lPpx(2%e)XP1&9<nf=anQW>m>==M*4Eg1{%_;X6;?_H)u!~Aw<k*n;^~k%h8F}IA^w~!SFUTh;FnC)oQ~|L9<9nXJ*3F+IYn84@"
    "tjB29Qg#SsF>G|@Se~7S%8PTAYIh14M~qeL(D>?Ves*B515d2*VDE+M_p%*xV}k0*^E;K~_oQc~!WX-sdOvzCyMC?TcyU`TH;HGlt$0Yavo16`y$~zwfT!K}re}PogAiPfc|}Wy^4)70Ph+JpSI3a8xGpySq20`cm)nyMT20o@czgAzweq>{^|d&PGuIUQ$6iclX50kG"
    "92AE~me+@O1BCmHnDzZph`N@&wd_bOd$Jjd@dJm_s&;wK7aMbzeT|b#Q$vl`;i|#z#;1~eU2e7$p3z~ea4dZnj;3cU3>=Y9gO6uQXWAigJUPA(Q0GmbG{M2Lcp3df`wO&Y4B4X9nM6~!O(yi2;^%AW^A`e-Y=@pqM-$#oKFai}1tn*}0%7IUbX|qM4kuKYyb{}z&^(j!"
    "uicCDx`}+0pcsamAEYpQT?m|duw$=S_GjXd@4pd(-yGRNYrk|tFy22~?L~yYvzPI!KDZOlceGcK{T{z5`-h$B_4h0q`ubtE5d7Z+PX{4%2&~cBP0LAx+K3hxx$8?sMaf|cpOh1|XsGJ@J$9fjDuoUb9usPMtT-T5i&hcd&(Y&~e@_R#+de<3mNgGL>2s?_8*tTy6<X+7"
    "5|*8hI5fT<!V3<&;khRH9nAFX;S*!KRjK8MGb)5uEn6R41Si|oZ(k7gWjNCZXC<Ah6fJq5o8ac6Shf}JOGN)o`!FLEPF*&-q%j+fU2-_p^NUkkFO5ll>fK0&^?HQwD0kJG^}&6meTC5n*IQ++jwNu2tZd7U1Q&Zt#ukes%YC5AU6r@!SkExIQ2$(U$|!@<DCfTCwZ^g%"
    "*{DGK#mVP5tEyNDC@^^_Ti*U0oM&HgygDTLv-z}qtIET%qrT!C@pw;=YCOsiw1O*q$UnQ0P=l%0dN$lJVO3#Y=~MBIx0B-y<=njcQR3-GiAbt+-r^kUG@Wl10%#Sh2>mtOa0u=N*z?wHCm=ALUlUy(J8IKaVBB}zyni*W2O!WZmEn?o;*M%dnlx#*EHN+f>k%+|d^bK7"
    "0f9n})@HF!YwIVW$lZO{10)yHK*6O?#3u)L)`VQ0C(arOBWfee{~8Z={Ym7`Uk9^WDpS~xHcp!UF+g$4bm01`{E@*_Y+=l`WzMz5k7#jmwqX|@d}g3(xXuz-R3r!1AF$fda8C$COZ2m$Mc-%B+fH;7sA$?kR&w+Vi+imr^CxiIyE=l&CC(eVwxV1x<<Ex}@_P);55-j;"
    "+X^Lh$GRPLK4V>U<1pRJ%RFHOYY;ZHs#Ta5lJ6O~Jm@oXwvTW-6WG`&yv=u47B6HYY$sdnch$GF9rmNAGh!~Qz-q6GJqou#L1F@l)KujpJIgT!;F9~=JImJzAacmo_qXf?cA=<`Bn!Hi85)tF0bwiFC1;)qF&T#z>#^R(Vf+dK7%M)W$3wHTupqPFt9u>$THHF-vIYlX"
    ";V9RW#J@t%hJ)4U!*F+gG19T2(hKdj5cW1(3w~b<q%@cwfYpZtJ@)AOUEX?HdOgJ5GT>#FP-s@o<4E2vWkVv%O6{Bz@@rCzhMPcwjbGnC#tazl{zgoeY2ZLvU~Y?e^xfVi76cp`nI_5sYGs3i0)fF9yLMoP1o9xkfrxO~`Mi6%y_g2Oy0I{5w8Xq(!NjjZi%pF?jnbAu"
    "DApJ(8L9-}Lc|OjvLcNzgftTXhUo5SmZ;%+!f7p7HSED~CrA+vkT&gywjSaGHBdw(f;0})U@{pH!6{HYWD<!*5Wxx23dpc<!HEDuw9CtoltL1U7HKr0rE&=a1QCHJhMOdk8%W?`QYiu$Vh}JIc7~UP*=*o0m`D+620{x13?QnkHBdx}1T}Us+3Op_P-KqsYj>Kt2Ob#j"
    ">m3@b%H$CoB#U7)mv^`wgJ_HrI3yPZg5IjoS)z=Fh-sD_NYsoj$}|;sn4IqEOIRtS*u}8K2XW2^14*)Aoj5rThN$jiuGk|ui0(T;!G%*1Y80reQnLX^7ET<DfQ1twr<gEMU2Yu9f-RSFF#+Oa*<#3$h+9B7!*K>;VWZ<r!wW>WmKUYG^rK7HVbTcV4^WJvaDrS4k(8U("
    "6bP*-GN=$~nRx9yU6!GCki!jbVAn0W#_`4LSbIGu9KSn;!P~nWapSj##+{TfVjKvX9K5_6U|~pCdaCgrxv>;g5hlT#ZDVM>XO}q{IbtkhOT(D1L$;=zV-=v&u3RAG(V&8$+~$je80OCkB!aoi9A+bvh%^zjV;tu>i8%)$<4{FZ)I+x99F9ztB&jqR4viFmDuMZb0sfzs"
    "em>XUciH<h^!dF_O8PRNIa`D6p{F)C+1AGrFR5bA3#8>e%(HY^b}d|<oeb3nU^B&?o5ynU%WERnO)RVnI$K)|`5S3%V$129h84BW<~;JEs<QGIX|2J=TbhL2UnrU`Yr6@OGg!LZXtlzm*ZUs;0*lWgLlH#~Q4ms55jM=i?%T3L^W3QZ-ltZNA9z1a2U9@~e`fKFV;I=@"
    "GwMK`>5>_m{rU8!jDF7GV;TZ?&tzn8lk@%=VPe4o1^MV5kAnm+x4v%rZ(>%Hpjsme=8gC<jyVvF?>!yr52ME!tzaIo3yab5kUor);Skdp<hSFtkn2O^asa7rQ`;u@?9=Q&$`PYGU5r#WhEF4#_T=^BHwDP%G4Npnq81VdswU*U0^YU<3=kke{h@i=dh0kBXc{ra1*#VV"
    "+VjYLAkG*9u2oaq#(w%-Ya}COlL?luwttx({caFOvvI));Lb;6+;3eI$^{p!=Q)Z<OY7HAWa!|}3&0R>k_#H}?l!y4mV=F$zXNg>tlxR1XkS_`BLhL?lr}Y}$cTm@M1(Z@{yBap+GlX#k$j;%jAnNL#!CZ)AiOlg5aq<!<+i0c2Nbn6MjRknXm32YoFwB#yrslg;jpn|"
    "4j*9fPI%!{oQ@tleC}aE2WV#;9Ra{V?m3{+A@q)qs^W{I&%@y^Ba$1sO6Ilu@kJse;G-UGhKt}{g4l`@IhR?z^ocGp_upJwi?L&P)9N<e@NjP4tpZ;kTjU&S(PM*I!mw|=1baBH_nF;g@NjRKK1bQgt?LMd*Z5!+_sPJVRAKq+!C5NH@q3zs7r%I2UT3ZKh(QI7iXToH"
    "{MgayDg?Ma^b!@$g)no`Gfh(l-_$yh)j|0`Y05B1gM=FULd|8{qE6NJCd3C2N}!tut9oJyyUOsctBa;F$P~b$FL0I=J%rTa`z-xI9gnm?oB|+2rbGq-;LMUhBon?^eskyZ-^?|eV+cQu&wB_TU!wRmmQ_eyoG%I+dcGKNZ$1fTu3ccw&NP=bGiC@%tsG3qM6_eH1hgzi"
    "!o(tsO^F!o0zsiP$A=Rt7;T(b*Z|EWYH=|nNLa8a4;e>Dl&iUf<RM5>6!@@2G_1r!NKLIEW8aSqD>;?dQ;zE+d^lyD-*ISIA@QWbDD{0<uY26U!;7Z&foGA2g39V}CymY;YfOgrlU9(MNNh&8X4ci`quWB#{l7JPoSEx!#s&fw0LDIu>=V8w*@rs>IiDFM0ak$r3vaDV"
    "w$j{U*hXg2jWi7bB`ioyf(n%$_+_sfnOlSyoFYyp5ywnW0jo;@`Q|om%yWBj@>2KU{0334xmHB(K$F2xEc?9~lOtBV{7c&Nw587ij}ScTpX(OIj6J}|KDF)hmI)VBt2a@G&D{IhJqnz#w+Iv=4u|)bSFzj=#x1%p2MkP?x2w#CT<om#jD{vjHiC6@tg^S^bB=2{f*3Zo"
    "h(ybYOlhXuV*$3ojByJI+YR&MI_<hMXb{+&#s&zmF{QlvJno+jG6oRe4r3#n222YYJ;|sfxUgY<h<}nGQQ|dBGPxD*{5m`ohEq7@axmQkW8!(RPk$qG?%@F^z8oJgg%FCm!rYMFZo*G`?HU!gF7z}<&^weK(`nue$HTdWY-AmXGlA0@URwxK`_&`ibDjJx?hoP}vDPQa"
    "JAMht;I3sb@8<^w93J16_!;~?Um=f2o0a#6p^v`;2AyocarS<K&>Ehn+zdHTNWq}1PVJ!_aN<~N(wH642ABL=^^bUXP6Zt=DIYKw&$AuqQ5AxFn@RIkq>^$ea3_Kj{@$PAz++(y$)wz|HW1L-bB?%EE$dT;{4&dnM;<lfkum++q_NisCiIZKk$D~ie`%DIDG^B+)VtVL"
    "7MTUnFIGs56@pspRBk0Fm?5lwf|Ra$gbtKuC7otRPAqF<f$YcQ&V5gtb<872NJ<07+b7&)IN}WR+uju4qNr6C)r^)!)nI*{W0&j}{HgBXYCnCn@W0n<`}JuLn;Wm+z4iG=5EPE!d+YXr4)2#Hu$S(*e^<)EN04+LrG1XpM#RU<fP=h_`QN4PMO0Y!ff+}U9dTsVWm@fx"
    "ET;~G$6O%WCbU76ZOz_TY;5usJtERFE05g2r!Vj?hCVEOMpy($NC^lAX%S3;^Y`?`EHAQ8;&06Q^7rX?_@aC+kHpD*t%A<Z5q8-7K|=`&c=>@ZPm(P~Q%d}nn6c<^)7&!o1P=qjb6tSUAXyzn2$A8qo3ZcRkYkwCznp$W3q#NNbwtk~WXuoDt|oS=`fiRw^}gVu_ZdE$"
    ")7d^#?yur6cP?2({pjZ}?2o*uvX2bjcguZVi#QBKMhs`8MNU+fC!wQ`XgaTBGeHl6ugz^bRY9vSIZ_<<UZ{nnpOCh@mk71J6iX(A41yU9@#`5GJHeZd3wFCA_?nj^zjiT+-&hdwW_bsg)5MPc`No{EW@HGlgE~TUL^2}xry1h}*oXU<P%<^S4N3N4IbQ=;Fs2T+CT~&<"
    "XdumGg^A8&9rEXy&So$}Fo^Vx@U0ocZ;?8q+^oip)5%)hpCMvF$a)KtQ{s(PrqzS_D0FAKZ8q>@#0#pqTrTlL0m}9y={j*w>FCwgE`zqj*16pW8F{_Y4l4^3ZNA7n8uz7sc=<!j?bH_shK~igJ$VMx?Dc&`+4NtkC7(geBNUDu0_s$UsrKC)(3gKGXD=<V(3?%vECs??"
    "=W(^{&{;XI_&9!t8X0ZUA=G_8L?<J@S1SA|2%x^{4G=;GL}oB`xhB)IS3^T@<aYVPkBj8j#eH;(kvwbWIO*kalN3-&9c_-m=SAkXC-Qw?sY}tL&piQzhCXP;8!S;CjRWZNwD2`&+$V19YBgEgP)t{5{;#?5*den9*y0f<MPJ;2<W5-g&xT-X=0XbcL2DK#;m)#!L7~;p"
    "pk3cBdZJ;lOJyd-4GyC2nh<xTsZNxWiU=nMwYt>gS2}!H@3~gNhrGAib8{yQ;sh?ZCUJEr5MbJ0E#he@#d2tQv3naEf3{GhENeD9V5dtuKX?h(LvXdg_YvCa9g8LI?dG1V()zBLa5lihdQouOYv+}+D>yA+<CGu`nj1oF0S$=*X|)UkP4hR`P8gZ#7utnz<G#ll#&#AX"
    ">Z)iHUe~s(%;!Phs>6F-vu2U-SodGbRN=)i>4g)Ttxb!*ngR*U7fWI*We$B-HeRjh-+UYSl@4?#y;ZQqMWYraRNu|na5IfHFHt#~qUbLI*^+E`>Ksn!-Ca3<Ryg05U}tusdtk|2N|tydk3jARly$lhDk*)Pw!^;kEMzAuTaLUq;j-~mh$v<{AlT-kp6|Db5PjDVa(mX2"
    "8v3HRd-9}(0QM|xkvGdIoI2yoVpVE!s9X?nm`#Gwa1rde*=}o;4_6Q?rHGt2)vWinJX)x#;_!%Y$QVOxfsqg;ohWMmI<gJ8F$ijT8v4!i?|5z=k%bOtj55B#^OV>YNi;^2xZ!EgL#%TVV#!l{?*fd@Tzq_JZYI8a6lZ22NW}ifAL$WW@}6r_cNjUY9#3p`Ctnbt%F)1M"
    "_};PZ$EnB_d-xypPx}6EUY-}GXL?aIF^JG+-PDy2&dcgjiV*NOC73XT){wWF48IGrs2w3lb;#YB*h8#N-71x;9*6D5!a>5!4LGQsU`Fsw37#UJ)I)0@v~G}P-&w-~FV0JITS)zf3}CCJ`y{qfF`ls@iGJ@-$ve@pM}2kSu89s5i<2|KsEq_Ma12#%lsA(08)$Fb7pFTa"
    "A#SKQ=vzf^Z3pqhs+M`+)igbW@ZBG9&}98FL6f8c`L3?A?H@k_eLLRw>2D6m@_Kj{q=gep&M#^iWKTMM&~fdaoodXiF680ckIPb`5L)}9JJqZ7u%_u?T&{g%eH{<yFGfc_8oTtxcu#aZJ0TMH8hN)4^!<`Tc*#-@WuQ9x91HKK+<_eo2yvL^-e_3zQBfj|u<th=zBjNq"
    "pxQ2nFLGeZ-t<?U{_~-N^)QX=P+gh!#f1~?^SpcveScN1p$iE-W><a%E)q9;cqg750muj&gLpgGWlM3deEdG0SeD;yTtA76oLTcYzJip}0=Fr_P3>3Ag~;~3r1I~+2r$x{3S#@we`-cLhATbwohAGjHv$(RfG@0TOYV67nSCrUZR$sMr?u-vyZhW39ID0crr%<E$I?1Z"
    "Uf^B#DjTiG?w7e31brfoqm70f$n^q?ny!vOgKO#?TG)UuL?v@<{32`H8*AN-@O7mu%|kJcNg9?o#Zl?)L9pueLrrJYHYb)ynCS^?`Wq`IH>POh_vi5sA%s%w=RME0xRRKZ(!K9~LLJLHpzv3c^&bh;OJ?g&wzvus{pf-T-RxPGp#71~c6JXGJW*4AU_ykXj=^D9IKE-X"
    "6WTy6h{miz;TAH~oJWr2qdrl{?+OlcuB=IU!}J<=olX&VCpgw5Kf-;dUkY88bZ_1#);QLm28Dgj&wQT2CqS1@#@-1};7XQ$6&qa46@$<_m5YF<+Ow`q0v5x^bjiYH`>uO`r|alQ6D#i;jOe5-8Mr-{3c?N3Ev=HMV(PTVIR=I`VZPGOgiCLG`^DN75?dFLa~p#4fPUc5"
    "SwjU=-6&AxxZ>&egBLZeX2@Rfsv8n}2{mWWT8Bez6xLShvZSg=rXnDD9k<Y#><G+RocG>dX3eCeiG3B!Xu;=dzHojNdR=p8CN1~#3EK+#{+j28IMepRzH0`qhDL<@JT|3IUS#LmtOdykVPk`RHSjJeRm{JLZ1FAE-0zte$?tIk7$rdZ3M-hA+eoqFk&|@RLU)zw(Q{zN"
    "*4Nw#hajhZGdL+ATMe;6+kMho-rWA40@tg47U!aUyJwmEvCP)h+|np+bpv6x^s^5kfjqSOjCdcli_^#Q3^?g#y1RZ+$=}WqFXCD?T}$x{d1)DZ<TX_YIlaT#XnFaD@>;QjYE#4dw6lF>rx}-cY2Bm^b4fTh$rNlD&M$$2rl%ZwsW3u0M`MYhRwvS1@`CWS-Y8PTAO+pA"
    "Y5m&v+6Sb27C2!B@(&t^$UOIOA)JOmpB*`Y%&GFiz#^`a1p*ASZP<=!1ib8#+h0@-RJ>NI*-Rrs?KiB=_DR%sbrgaZ=9gLo#Dlt{+wgc}hNKMRh|SjxDjd4dwY`pcQu|Ds>*!ZcQt4;(_*iY(oh>-Z+Dt)BR`IIeeeL<4A8*PD?d;~=6->pQt8=5hEJzuHhf*%E7g8^y"
    "K;MEUwTd8}1W3?OrtPEE`kt*qzqzrd1U;fb0#z&1vAR?za8xn)w<71e){vXc9YswhaYg~Y+v@Nhf<n=571%~%lX&i<!%RcoWqHL%=tTvd`bcd;WXr8O3m4U`GQlv^9Qn8{$Yz>7#2yq^_9X_V2-sm48ocX)5f!uVDa3V$okM|}=2v~;Zb2-WSLUH}zI}3HB^U#)Xt>E}"
    "eD8WH7w1YFc8hb@411~VzBW<@^Eh=!=?hz7f;pdT2<EmVdg)7o8#+6LYEP6e5hy`@C3ZL36Nxpu<hOH}G1oRUBz7EEe%H>r(DXB&8l~5Bq@LEUcw+mZUhdKNr4Si!QgYahx@bQiH2>-G`v{gke-J+V$S!^%h)fzB`xsOgYSuAe=GCoQLB_@eRM2Y0)M1dB1nN4|jF6qQ"
    "(ZVc-O9%%Qnhc1MAe*A**yNE-!YR9O;m)jda_HtGqohd~h2G;IcSt%$kR<{M9)1ugNJvqoNGhd9lp{p3><n5&lFA~~Babm>F2>k;a`4${HmV{a<ED3JYwo?~ORI*=99sDFTlfllzFpt&|2N2E4g(=E#1IXLW=&?Gb)mLhY0Zc+1vG^%rxfVWMMl<4NfEUJqFRF0VhSr^"
    "#2aR@vpO_m8x&@TCWCBff*6}@(J*MhV$qChBNdA}+f;01r(+cCX`<1BqLi(&K_yV@O;AZxNgC5qLmNr4jV8p?&U!kx-<Af`(KW6UJ$5c*d^;;IqJQIUDqVk(VYol!5{EgPeC9Jk^0@rEa;;k4Kq=kv>~QuG7nOF2)OW7mOQ`h5dpSLnCl`mQXf)fUxPpY-EAxGBXKt{x"
    "gk=#1Tuhr#a(3;{Hw3IHlKC}xZ(>sSy2aiM>J~8VWNd|H4i<QWZuIO5nGJGr$u`zb+jD%pV!>ch5uON!2)K2=r)h@?drsMW|1Yq~AGymvzc^11&alrnzG}Y+7um1CFy)M682TSa>b4F{qnWRUme^{-Km}M6bz%%_O-wuKBmgdfq#zgkXus4{z^`wE^nSnWeoyjG_rJCN"
    "Uzkt<{;x4eR83G(H9p}skaU26rbL2L0Stiu<^Yn0AV}xXcRSuHC(Em~01L5*0k8wZZx?dCz6iYvmhc`8tYMzs479L?qY!~mzN-wQOn1(PcPouJX<VpoJ&T(p30;k(gf@T;2{+SQTP^XnSYd&L)>SrD326<a2!I4ayk73;mxE*2cOD#iJsj*R1;EA-fCCUS9@yMDhuUl<"
    "N?2OXcG9h=TtN%~L@)?|#dzm=OB1?)qRl!MollHe;E}v+0gPfx7{uPy7@-JN=+@zgq6Im>cny_uP$yi(5OBdja-<LO5OKXY@`Jt>oN!P$s8;XL{W_d+kG8{a=k+*5N=Z=h#YynWpbG7YS~VT)CzQFbNeB|>HVkM`*zLQ(uPA60AwQh>7sc}%W}t*iBw&g#A)rLCOIN0~"
    "tYIH?JCpG8r;K1E!+osT&%uX1(;rN9utXb}U_($R>0EMT5$38~$0qhLG+4j{SQFrKVMS{_@<%)p4(0q+_sCy-055oE&5)LRBy1uFR2MajU<|`^UWF1j%(&v3<TX)1edibeY%ya~tUXQ&P+xk*Y!mD6hC~NnH=nllJsCp&<zbA7F|8b#--arcf*v;0T(LFKv&C#7HZ;^o"
    "%tc8-LQq7l6-v;trqf{9*fu1=f@4LEw#u<x$2PH`eiw@!&Nqw3Mlc25L-B_>16hdRL=<539Z+>38{qsdgYm+?_Cch(yu?8#LPi@2j*oNakE!wuX(S@FcY?Gkcor+8fqpN2%0D5Hs}dvP__&W|I3~Ar3W57VZ|GJR()(xh3802|_xqkr<J^0}==UHdDT;uqN(hyq@qsY~"
    "1tknY6%=V*3fT;XCNLW!GT&-eHQ^DiwTG@rB9WnqhSRZ@IvBx`uMDKdab|QN7{<Y|3}_l@O;bQoKvhLBRShUm+iYpH3AWov7|b!ivBF3jdT)to%N%%lxOrrlm?C0`3R+q~pec$XB7z~HVhSQciYK;akZ)Y9jCkdwtM6x?w#O>~G{!MDHYX(kK*Y2oMFLecB?T!lh;0J~"
    "hR`-3I2o8myVnjH7B+)D%yqe_WYSHb8*Kw<uM9K8BChyha;=eS<uKULhSExSWb=$~mU>@?d+352X)<nZv5mFne0)Y3F|$E9&KR+S3Xmy!10RFyS<h*%F@|qTfs+$pHiX(vO?J~h8=79_Cii4_$FZ^IN$Ca|euk=Vjr!Y!(n8-s>v$DRR;(oP3|QhNh+uEE)33B5#m?BM"
    "_Ha8SBp%N>p?_^S7O~NjVx`xy!xFM27ElY~Pe!C9Eg{-wVvxIGuX4SmL(z0aMpGXwKAXdUvxMtx>%no&lC}wH2F(DWh)NiMh=d>k5CSChyXzPrY#l~^P=h$|k`Ey{_Bb1dDYev!4$cjfMA-R6rc5_b{tS5rfp!c<D~Uc*YgM#bn@O7N(gQ-Eyz*#QmkvVi58Hq}?c})^"
    "a1ge3htS}U5zn_gZt%7w<~x1UOGJm}Hp6ZuG#Fc*T&V}UF(N7)bA@SrF60wf*}Lj5ZlN-KCRplcabwJM_-Y+<kTPQKxvLAEwN@ln>BNfAP+DwxW|IzWuVi%0dOH5AyRe8e8ufa`5Or-hq{w?{=7k!fd{k|aPw3cpaV5imTJPKDW2ZKOsx~x&lft=QfOi6b4`AfeLiyp+"
    "HAS;yKoI+rde;Opnu-fqmi2)kf`gm;e4F1>+j(i=;K&TTxv*P*w>5vAadaxU%wEtb8zJNom=scE$V{beatt!}6UNNm@&k@QhCfq{dnCYjz|DpzEPt4Kg|ml-nx93GF5HB&Nhluht(uKRCeyAVzQ1*2=1~0mqtIKv@H3ToSnDbAyUrCBrEEf2wH)xS1k=>`zOMr9(?>k9"
    "BIwwS^;@~TYJf1b5oSiO8h#9}7g=ZZG6~uXVB2)|^i^W(mc6|gz|Ey!P>Nme#qB?UDh?0lizOVsd%QE_cBeSnS(qD{v}O;+8E-YEidT3qowhZ-2Xp=IOLh{FfLf9aX^k*XhOw!rnrgO8P;)wn84xIKv9!iE+hb!)%M59c3e%PvSmn!sep#7oj!;q7gV!xx(1mU|sX$=F"
    "D;w#SwNYZuf|Py>;<@rqqQaP6S#WE!6uk3o$)mayR41&~ax`7@kkY6yZeugeuFV9_Sp~hYxJn^~JKLdiJJs7HL*0)jYc`efSi;&e1y1hs<_UvKHH`Q`Q<T>RXcm1(=<IK2ZV$&AW?+qHs1Si;g;XIcT8=Jxgs?V=JXR2h#PO?!j^~@ODPES!XgLn%(uYFsn(<;*J&BT{"
    "^kGQi_pnr=6`XU<lMgJkR27vtww@bD!*VdLux-OWCTS!9vI91oO`zc6jlk2Qmu$62loS-!*`q<KTrvoITAX<6!)ouqwsnm3NiCR=AsDoh0V75vAQu6M0HXu~$BgPl4mW{V(z;!DJXV;}Ko5t*=*a{+7LL;LVLVsuu%=DWGDG$rkD^ySJ3KuG)av^WISLQ3UvAnLtMNT5"
    "Mj&t~;ij>CpuNV|Dq~?ch%kzA(Ji>u5H7ceRM*7yphJ%<=;%!kdu41P6ePT_XL<vMS?(aL9UkFKjL=*cTnbAgfg^nNv0rlDjxlaMjM`rn*6{I&GUx=kF;e;+jfKr?6RL^jbW!0f68y4()K0mK@(&}AZ?Ulc=-p1i{Ak5~?_Y`HCtb+ruf4mwZVA3Mv)FDKap_&~;kzxq"
    "#6CKWq+-D~fNTM@+SR25I?&UgX(<gUL8W}Ye+zl~?(!m(Dkc3qFgNXnp8e%4gFWs(MaV4op|8iI4nk6rBzk=ZH8F&*Xg^Q7$R1yLWZk#td=S{FT=bBg-igwObT_W~PuoCan?P0|T`g2?wB$NLJ-n={4biIT#iHS47UdR@f@S<8m)m~=HW)NutyQ0dGDIid8Jz0ca4%57"
    "vy}Z5w8Hk>FC;c8M|wQy(1YGq--r^Rv&pbfV1r%_rc9{zHBkcu(!SpT1fRKKyrU3VHtAF!7*JgW_g<~E9dc`{Dl+LN%EcUTIOUDA-uOMDx>J2Hj4bxl)*<BRXg)Zm?#49O+C1~7lR==QqJknMq=>3?=}IVdq=G_<DWE12n%0v^qLX6<v8cVyaNcfjA3f&o^D?R34_OR@"
    "W95!UHer3Qt8I{7O5Bjq;r_D9iVEx0dr{$}=anOab~SJ&`?9pll>;5`<O`@(D@fmjmlV5-h&Lsv){a6Lso3=|jZ2xi9`0WF7$EH6$!ECpcL%G@!40rt0jH+mfg`eyZR9ndtUN8=$q3~PK0@9N`>;XSTZAIbjt=%H_Qn)yH=&?46_Py@lq+<@1r>Y1uij2aIReJ`AX8d2"
    "x$!_Ta5$*~!Vh-ae62^kI9z=5j20euwA&6CAcNgp6SxI7>ePd8KRil5J;68hg~74P=zt2RY^bA&L%nT{?_#;`TOtV~0}W$CXQvQh4Fh11Q(XPBk~Ia;#f4wDD6-GqkD;vk94<Meq{T-Gp3l|#rRNlZ^M*KnNZ7r;_Bvq#TYb-!@{-lyx2m4(Xf@PEloJ&fj0XkYYgf9d"
    "24!Lz!D|I^c6Kyg_bbm{)d>?19USj!2ez>1->{aKk2u-KI;});9nl{_ZhbfJ<KmM14-sSA8C;*n9kLnaZ8Wj%mXdpZ;fm2;QC3-C=!t7N*oD4_?+55w_jK|(3-6Zi>4pt^PX})1rjElUI^iH)Z>Sw4`Q|>^4PULJVNU&isS>w<z0fb;Xlf~tvfj)tmrF46fx7p$AH(53"
    "Dcv=5G_0|%D=8u?N!q8}V^a;d@7aj(tRU)GSA*_>{Mk|A2=~3QG?RporO}*JPX*|6tZ007W+0%T$+G~nROO6}U2?c%*0dL)Aidb|x$$ZgdyXo4M{DW^AWjoI4PLIi)k^qZiH8ZCO7v~VByYB&^L!UrQE}3~13MiJqm{L0wV`_7gG8St?#nM8tz_nvg6w!2>_WNvy}WnD"
    "-b&#hxz%9r6C5YQUES83b(R+LDguUB80ISqBom0%v7G2oWXMU{DTnVlw++8NDU_1J7%3Cj*iiH|2uQO_aI6&CjSp@**>mD18ZAqu*cq#g_-%Sn`Jmw42V|BjY&Cl2s}(?wV1vpY2*pU49NTQ%QI;mxZNechmtLo#wp?0S8rF$^z9d%6Kc<is<yi0~+5-gIt4l`_pkE~x"
    "Vh=YJb&R_5`fY;;Z#d@TIXf$~KUlZmzcG7!ze%I6!R719q-7(_TiA6lIvrLs;9!ch4SNDQfzM9fHuijx(t1j(8jVb+aB^d{Fn#&^0)zSH?Qh!$BQV%qzQT$S;P2P=_AE}AhXsfyMXq7TR9A+WPTcFNaWG;87)lHvcus<f)kI1b^QN<U1`dQ}P)!@7doPx*0}C0@Xb#FW"
    "3x3aq41|_MRj{E14B^*yAtRXb8e4+x0CbmU=;0q6hVz-fcxp)<1dclm5a!c*7k5QlKL+->=N6d%aYc7S93=0Z7mOuaLcx~l7{$X51_UT~2q|+E7&Fj7_}z$y8!rs7LEh5E6Z&nt&KhI8uWFK_p!dqMjtUkwEHp=c_LOtIsNkWo-Y&15QqgK>9e#$PzT>DB;*W7KQg#p-"
    "@RNe+V^9=?hTndHRQ>s-GQ#%gISH&Mu?@s9zhV)txldgcrtlykw!HH)nAm`Pn@k<siBj?qCW-XFK`O38DbVM<K?Zyd*5^HO%uh#(@~|tqo#>Ta+C45Z3~(l^4p2%}#|pyG--CCsHSKA8(7xrs^7w1Ge>c%3<y(mtJ`fm&t_LP6Pi3MY7<9JsZCF_Z9A00B*f)%e!I+M3"
    "dJ+j&59%EtsY%RhuBs40S?*;YVao&~c=lvWnQvQsn-<B2lsO*d%M>Fq!Qqv19f8-9l1Gir$WhGQKAAp1r+ys=*YTC=_hU|j#o=6*nd6r2`hq)&*mKvM)OVqN%jAg;T5T@|3EWMkfyUbkWLJ^dpS?H;KE5Ftak;WGR7<HRW@PhE0&=IO6-|ZYnKR}$O=PZ*(a0RW11i?6"
    "B2`UER?{`f2c%<IqU8FEK|s#)SbnBhN)Z$AO486(3gX%1tgxLGSgGOGrg;cA&IB%Od2B|$9-&EfPt4JX?t-ENHjM<N_ZYlA=33*47o(!L#;!^0oHcTFe<CQbgHJus^s)kG<c&?UjXt3c+BbdNI58q<5k6gISXhS%I&Fk7{rS0VxuLY<F>eGYqaFsOipbNE#e!k(LcaUK"
    "z@gj~@+6-_rz-p%;;E5w?<oN<S!i$O(Ff)j-rSl*3LWOmB}`rxI_v~jF``opM0wWK9~{+my$r)BdT82aOH~6yw7VsN3GvYi+U~4ygF}qS+HdGO=vmQD<!3x7O3k+~L#pS<lce)uPu*pJap}(|AiW#5Q6RGynQ}ZA!r&b~{_R$^sdb>8G}sNy4eou&?D}*>C~Zh~v?mNi"
    "St$3-TbY6CX}fQ_Bt7tP#mL}qI5?((JAti7H(|J)F@3DA$+wa`#wC^B1gWLi<Op4mQAqvMX83y=H7<_tXkJ`)skX7;Ss`)Z=Jso`7eWizw88asCnGFkhPnI?53l{aGM)4>8gG4}+oGXi#VW?!jz?B)iEWW&;&v8|LDpdvf&!ZjsyYr^k<B^frx0-GI6)!aNOX0fVZtFX"
    "V+@u*2^tSlbloZ_Ix-9*?wf3V<k59uo<zJmJ(+2-p{7XFbIQvXBNt|03~;-3b^mk7c|Xac_GYtNCX_KTgNQU*(K118nRYQo+ewO-V^IV%HpYpFHMCI}#E?-5HjGRRMu@aVGq%*xux+tHRP95EA*N`Ep*30yV+_P-brlj;F`cm#>BXRn0SxTsg4nT>Scas=!>2Kvm~o5|"
    "8){l>Mx0KIIZaH&SlD7Bn6&JgFzKM7s3LYv0R<9#C;NYbSGW6B|8st$;Xj&UcAwMM%=mkytcfq*DLHaz%G@bz_>YnyF6@oFzKmv#G53)tyRwXvH;!rNCD%>OwUkP)6#Ip&Zdvmt)ugc>dKy$6pQ#qC>$N)uP`fT14VKOVp(|S>b?-)KQqGj+eU&ZhH0!lxmb%Ad%-1wY"
    "8-PBd1ViEk0ZNooP<1YXs(>h_J<m6n%h!B9pcZgMj;)(=FAgS^q2(dNG1&e|AsckNjdSg*$KOP`B(Tb%L!zO+<Zpj`?;-WN=J!PQBei~iSdeb5%EIH)YA?&^@R8&gp*jVs&26w-Hzj()Gx{gc7tZB5PI0%3aRCyChku8FEarF(CByTBlg4-UlgFug!v_s=X|KIYodV&M"
    "mQZD_y018%3B+1t&ax@DLC48i&O`)}NeTr+2Vk|%iN0Aj5X|s}w)jJh`#E-o$+^J-X~ee)c=(-dc-ZtidY?o#@#EoYrNXC2G(n0MD_Vt2?g|yn*F9f7odWTkPL#itAACNN0|1B&zA=+Ld8JcV8-d~X27`_YT@KKVJ51&jfyy>5UOp49s)w5yAfw^IA@PV|dT^*BGq8^Q"
    "ae9t~Bjh3o<)F12T7ZDoh_}Tj0|y0-1_mTe)kQ9K0>~N^3QHfW2^WTA3rQNL&DX2ZV+r39!wiEXRz3#i%qS794%eqCOB_()!BE}2rFb`U3Vg0%9y@^b8wI5ussuE=UfL~5@r_+Gl^q;Se1SH)VM6lStE}$Y(mAV|Lf;+&Dt8yNgIfB0?u6KV4uJ-fuNA2;J_E82tBalo"
    "#`y)MS=;hX>hPUM1@81B`wHGjyi)GCZRXs*;<fO=1pvEWb$hT_+dOScGUp(_5LoX?YvK+W<_gDq_<49PH4LZ$3mgmq<Y!>db|=TEQ(hWm0vFKYo~@6`wHM@oDg>V2OeacTK<&wsvPkdQ1K!SK9f%z6K=-$FW}g6SprD`Qpop8Z<lOkd1m8lBx#=9C?o8l?s~mzC0ulfa"
    "QaiCi8hzkHu0}RN@;gJpLs1bwpxsGA6*R{qo*d=_?gFVRNFcTE23IN`9usIfEf;Cd`R~PDwu2N7hooN{0TI_QKfTLMPLyyNJ76KXQ1aVp5Qp*Ig4`I|<b4oJ*1?5VyWxGXN(jg!H=tz&3b13BtrA{3C`F%p>-Y?K-`kZ-GO%FAF>o1nLHEQw<G*NR4DH6N69WOq#V@Y*"
    "X*K(^_wF>uRsne*(-k6xhVeHHNY3kgqb&%-op>L5f;b!=PqpICJfVw;QPI8%7j@0Tpr^Cd5YIzQY-Q89;NVuYf+d4U-Vep)9J>YQ=vUwH%6a36Q3_*UZg2OH_KyLKBJ(6R&4<sk9w_iUNs<T0?G2eEe#6A$r(S{-BMFtzBwQText<J*8_B!nw?PO8^mjBpydDnXOfX&J"
    "W71GhY2z4_^)NU((<6nJ+Sd!~({;gAJp<<%Ro@C5DO=dfM=O3BaqO3k^x%oRgbj8J1ecMO{*UwpmH>kvn|;%7@mJH|cX><B|2LOV6Jb#^k;<%r^S9w<jj)09f|y5T(3jL|I1g&!mhLP?R{?v!9Su}%^p1fuJ>Bx)KIdUa0~(CJXInHL_n9^k_qSNC3Br>bpjH|i9heW{"
    "<yNEwHEy)b7Uuq?d6N#=$_4LkM_<`d+)l!Z9yMB;$8+G+GP}1jN60@7`@l#y^}{Q0PJtfOc(}QPLy8ke1uQA{c~e$B_SkCs%lhI}z$pPxY-P@4HdeOFzH2BgCG;pYoaoDBOE@r^5i)u6LR@*l<Yz$#L~$!VT5y7hiX&kMf%<;H5I`_ElIEbBs(*b<@qS2NvS4d;D`mds"
    "F1k|$PwDH8lt}A`dEh^S$k=**DGK6))Z|NUg51c~74NE!onbt$To7o7zm?7mc&)~`W2PXcmq6eiK=z;~Xdvh<XDWs*^qr?`ZE)@NQm)BlBf)%rrql<lk9OoJMSYJ=2OWD}+_vR5e|G-CR1cG9?`ynj?D`<p`L1A|cw`HPUwFEW?ja&C*llqjzV3pJK>-@<2Co>XUB|RQ"
    "=bfl_`Qz>h-Bo9O9+WPMC9I8+$;hFiiw)d~-yrLr#H&-9_l&5$>X@ekSr*wU334tRjCZV#i>HRk?Xg7t*)xwHG=f|zPuRf2b6a=Q?7q}&)qC-DK`7B-=vUuRzGym}sGaGW(~A<t_3pLvNZ*3hVqS0-(|?)+_T5Ak8COn{K`5*6WTCL8MqWxt&~SZ$IA|lKso>z8f1K1S"
    "!?L{4*W3pSn>?89O~0~!;-z>cg6WC+d%vb7`^&+$pq`zK;g7abp7u_(#Cs)pe>m%eaT*x`U>S)lohc6GMRo6D?Y=FG%u#3wA{w}VIv{=)n?rjsJp*hyH`UwKXqZ(4qmbxhQxB`h4fG2Z87;)^tZy^oTt~s}&iSYC^n(fDm=r+wi%&Phs|WT5FvX1bSI+#of*ynpdAm*~"
    "3$Fo!<zs^QGDhj)@&l}AN6ehHv?GNz!7scV4Ir9&HHsU5NNe$*i=JbVy^!kaeyc<_=-A~;pi>M9o4_@PoZxdD-p5Cs!}=f|^_9H_3si%lP|$0GSG78=;#9pSVKQkv;O6rjXOGc``N(jBfne8ZNAkD2E$iVdp{aD=V8(sLT^1szfy65b-F!8U_EPpm913}a;2{5OUHK5U"
    "=q!auDaGHr&S*-S%>}?ucUV}0EjUUz^~><Y3u4IP^Fn^&cw6aQm-r90n)nd00m-cJ`0iw!UYF^baD3@o^<Mi#I|rejv(Wr2_4=^Ce46C}WylPze*Nu3g@#yeOX0Ck&==<jG$W&i`oqJ-iLsvJi#}ckL2(OcxFo^%lhK~qq6Di6Tel6ehtg<n4LP4&jbf$6eZa9cj5jaG"
    "p1iMW#$K}qH_tHP1=4NTIl23;6o9?}R=jr=^x$nX?<5ut(1<Eem1KEE=SQgY1tj!ko2(~+CeI*8j^XKJS0RtuCDL57gB0E%xy|FAAesd~ckLa(+X*Tb3>yWl*+~<-9vYi>J1Axz!yww~I4@b`KZe`Y>0ht}=X#Tif6-B`Qx?5_*E|WLnl{jitVPg!pg~ks3*LtuaXYD5"
    "8U<Cd@C1{qkks#?EulTzebYAxH(MM;QqI{y=u1!5&>xv-g1hnEookKuCGU{~dz;zo^=#q}u!GC|S-hZJ-OtP30%*|-y_bXNHR2(hDwSiK)P@KNC}6{w>55ui$U#{E^_dPIVO}6?l4~`t_=1BOM)!^}s`5PiN})siduw(a?*y_e24)@OF!5FJYC5AGwj*UwUcjS?e2_a_"
    "c~2d<Ba*6-ucPiw`^Kvv=_YiWv<JRUb9NRO^SzIN1XzQgvuWIuaMz@KW3;B@tRyj#2ho$8Pt1&-=bU`o(uuP~>|?=m$d|{p<W&+m%|ojKJo{rkzR22y)p}uuNG<(uzG>Q}_{Ac_g(QWX?65F@Z1Hb9r84B>C_yYvL4tutorxNFkx?l-ipiKaNoZypb0RFwj3Gf>!i)L5"
    "c0v0?3~l6ZEdC6|79*wF$4nqs;DF%Kc=&H<i^D#j4s=*Ok?cYASE>_k!_iCg1bJbM=Z$&~(38`LfP1zLMi?#&XfJzHp%K2>5Z_&oxYdT#{o+`wd2cx2w=5nSWD%pSZff~j(d~0PuN(cX7jIVX;yN^>JwwB3^oYSA6po*S?}B}UM;;!c0r$=DZ+PNxkTei6L%fmSYaDIp"
    "R;CaUec{_f6CgYyh3^<B+Z}G8hR-5tIudsqroQlMdQZw{=DUM@*Cd>XU4ssTmZI2p%*BDpA)_jdu4Mtj-r51^RDmf3Pt`8-$2cAa+<B2w>=nS@0jG}l!{dtxVZDUw&F|@r2^^TeLk;8@YvYhXw#kMKJ5QstesuQw&sn$-q!A-qo(33$VA9$oQrZj~G;qXQ20f6MuNmvQ"
    "yvQ#ap3g9NvN(4^Bo8}bv%KF@H|lrg_8O{+4^$9K3az|E)|VWS*GbTxSTXMd?#%C#xxtA|Vx;>DlplLz#|1#omkGrPlDQA(g5LB%+$R?M?B&F6;QOJfR+kCQiHExf#(rS%^=Mw+VPl@vC1`XPWVjBac%!iK>ecenaJw~y#qBpaB+-~l1W7{K=*LpYmIpo0CW9@LwDb^<"
    "pIw1jTMEO^*wfTztc8q^Glem|?`<zFvBO63;j3A}$?H#@2{FWFs?y;+Il={J<kR}Bg!5K8vebfkw)y4aPnF)7?Li6Eb^XB+x1P^mT-p0BLhL})o~T~+TP63^f`d>y+en7?`(0=I)i@-+n>zXJdt`(*`sR8ngUf8ksWh{k^O%~^;?@htcdI!uuL8|DaT8g8Q5QZwapn(a"
    "!*{uW{#Ey(#Mn{S_YmRd&f+IpU2te4pOY%3yP)Ultw(Z0N5;YBr=vilLg>#;ZdM3BX4afb^m)Vs;f#pG=X%G66&_8pDFj1a%KbhJ2L2+IYkr2N7A<~c!}#hp3x&~))C_k)MJE<X=a<Lp<R>+9ml4kR`c{@rr<w4?zf$@%CsUl*%UuJWp<{1GswpbbYfp4Nzhp-bL3qHn"
    "FVKe7?VA}HTwg}%H=k%{6F{tPA`C^)?3}6%%yQsqaL9S02As={gU%-Sp)cm5I>|{rbB`X@<JkXGj1D{~O4b2rIF=zEwf23n;SD)6>x2+WXnd_N1!m>%Vq?HOdHDNyI$tLA4hGtHLtbliGxZYL-mG9YtPi^j(VVWIqrI`F=UHdbe)zY%PmXoLsGJZgbA)6F#)*;b3D==L"
    "(dY#6orZz5R|o2UA(ViFcw1PPe{uL#(0a8%PU*O1z(H$^s_d_aq!m1GtgJmk%7c?bXi?4RZh2U>^zJS^na;K0=f{t;=)WO{5{zZ;hbgY2QfEnGNQSf-kKTF*atQW*u1}m+3$LTSBcR*P;|1>=gVOr#IGOGjOgzAvJoY{6l_~JC;~`zVq2<;VPjPxPR_h2~TV9Ziv@|4z"
    "*UZ&F8Q@N)HsL8ZIi0^~J>d)3KN@PALXrEJ*0{`v7sSDDfQ;vMu*ectPRF=X-V3|rhre(@Nn9L9Ul;0|m<e~#+2KDTSXWacIP>Cz42YFkZG`d?ESE^(XPv`>!t-}%u#avR9sBQ*^YQil>_W%T%qfs=4~cUz=6z_hWs)r3OUz^(7)Ue_K!h1V*i?h02?2<}{1Ga_NJP-U"
    "P;c`$)&>i|Se2lNw?Kr0K+z-h4M2EGRLKnd5tq4kxhM$R$1tK^r2Nf@a#`LR=C6Jm_a<zNa{Jx-z389=!kD>GTQyA)L{vd-rx?XnlSam%qipKg)MBz*Xf>cV&9KbG#MMyKij2dFDw|lUB6J4Xbd*s+qgphYG}SR0SeG`|9cZGRG&CDzaj=zoJs$VF<LJJuYJWWNY}7k;"
    "&~-Oo!uvXX$E{VhRLhIIWF3wi(a<firW-MvS7RogBqN<J?vIF(##oD6G_A|^I1f$D?2Bf-EgZd3uNI@17__O*rcvrHb=j?O%rU%XnIblczNy4?&P@5eR^lG@RlVGm#_ocJHwnIEvi8WQ6?f7yhrSwB9>)fgt<~nU&V+LuAi>@*VITA*>lg?eMbBk|A5N-cxb&E5EC9_)"
    "CL1{&)Ue{n%8+S1YZy$aEfUt@S;Oc`zAy{V0y%DDLp&^u1utkOA~a>8$!9F_MleZhEt}4{v62v@&?O#kB!f%$z&%NCA0+w15ZJnN#*k_E!Wl-B?bOd9|A<%T%b&ghw|X9dJs#C1#08iX(&JwsLC*bB+!ggE8BT+wEU6*qdY>GM($6$`I1p@k*TO_h>%&dYE_5=zZ8f>+"
    "{OGm7_6^3yH`Xrx=t{lCt?_e|&TW;W*wrM7Z37T|fxSuK>W|O>0@B{?y*utPjBmYF-BWkf_tn5ElO>D{c198SoaS%Ce@749LB9MCggP&rpG;rQ{TiSy*g+$h_VT*M$@}Nqgdv;{a6uOMAdeRVIDp=uGUbk3cs2pJfxvTG&NYg`D~<8GnkHqLdD007_3cRzbWC-&SL-+7"
    "PL0Gr6!aVBOgJ7V!jF11%sJ+lsKJGb8XC`b9WUAF&Q+WP$uEZO)E1qEi`-~08KJDP8G#}3>|S2Q<}yd<cy02;bGt{{K;{o0GDl{7>{LxIop6)BZ!Udd4zf89&a<GM#~j~S@!?g4lUIJm0+v3meRNszpG&D|x2*CMw2@7Zg$mQ0@HpiN`>@|fE949bwj;c{=qCHRN~Ii$"
    "5ol){FO5lcP%NzZ&_){tw0&oMO5byaY9s_ciFuCsf(0=C@fVHZ#&^u*3*CzmCT)Wt+5WYj4vh-4;l8LvGQ(-EJmLMY-yy)Np*n4ja9A+GH-m9JKEmk+sJ-beEQRPGSM3Bc^`7cmPX@xm3&=FV92XX5e0R>jAE&^YKooVH9urhOs;$eKjtbCgZC<#0635+LnGi*IS!BJ("
    "ile^!L~J*8r+|CaK=%hzdmK!P%eTG$1Me|X*gZt)wdKV~+0aBDUz@hfGQUM&$v6E$sCh?A+>$WSZ%oVLkt0<d+z(_A2ot>to+gantq^@Zj6GB%>PLD#RMc5kb4OAeP4*Yq+saNpzGLcEzD5!&yyK46hdd*i5@;G}hq;2vt%c=Ja&zB^`JVuf73H0dji~x;>R%CZJ}bSB"
    "fa3IcZVSb!>yt2D*g0by%(~LRLATX(x`QjzHxC89e)Ie9eQ~%G7Muym>KqMsu{!k%nVmk$e14b+6p~)b!QszoPLNo38@Q1k$mb}v*bHQPW<IG8v4JU7_H9VGtlF}?@8sSrObHr!+Vkzl-!8+xYokK^=k0rVwU~)P9@)y=YcAY^#cXngF=NZS8-fTEj-rz~8Zd$k^_B`="
    "+KQY=6@k3x^71O^5J76Y+LHTT&g6y;llJ1sCjdtauegXOCv!I+9AQENJxY#;*2LcHWiT}oa=7-l6`FZ&n7$6y0@omKkJ@uJ!3c`ro`xOfLkbcLF-$Ta+zl!xiC-~_QX4OyP47W-d{`U!uj&fFWT>8qqxI06;9U961qKki)d?z(X8YpC!qMoC5aTZEJIGt<G+j1Yg7kT_"
    ")5VrPz#HrNqb`%9U}jqJ0*_;@M>p^=e!LuvlU%6}q_?N<f*{p;`nu`y>?$W6hN0s?Rp?kp>DQ7YFJd1KC=@FrS9rKBPJ{96Mu9&9c?bw+zF?a*j-%2TexAE#A{iRRyyK<c26r(d6kfF355$4qW(6J`C7%qzbH5Kl7|}D2WzC^Io9RcUMs`}vV~bWlQx3v7dcLl77sR>-"
    "{Rp(VaHDc31)3~v0?!85UL8O|sLvbkHMLh3(_!q(+8Eo_k81Zp9`HEl&WWgr732mv3t>oiS2=nd>35DzBJ=F{z2~2|ULE=dY1ZHAk9!>Sljj~C9@E<WFn;X)fHCR#_u8_vHdHfF<ln+DGQ1%fIt|Zhn=_E0@p&~J-gFMOJ%@@Nxa6Bm;-$cSJQ39A=YlAR;o~+#g2Ojc"
    "6dMG*=ud7QhkM*I5X~Reyh+}H=uB$$*M)G|<K8z4DjRXRY4weBzd(W>MH>u#ybPh(NcGFCbpGFM{0;(x!R$T?K{zbfF6^_F)1mAeMs)bh7e}y-2yNp~A~LkMqmkQVp{`QjeTjl`<sPtuSsQK133<`pf`S<c3dD^KV{Dy=D%YFN&scCkCJ|>9zj!w?DE9-IoQ*Ztse7et"
    "7A7<_r|ZNJh{Z-2p$9bl6<+`azMF(z#=EQTKDAv24U5ccJP+Zh;%GKi+&Mp&t}b?ooNf}panm193T>~)WxV+5yQc8T)?+|~D@b2Tnu0HQ9)TW6?*w+W(BVW5^hkzVAzX|U-LWzptK=^2-UMfOZ9&)|j-SH01pGX$=y43iX~YG8u-^rDrq32M+~`^jnDyVD>>*)1hEQ)U"
    "u85{q3J7z9f`cPfBKW=&@w~#0d6&s-C*GfmcaIZ0?dmqhBxGc@qIPo(a<$cDatAp$3kavM=E=`zHHRNU4i^VLc;^?S67Xyj&D6~b-l1A`A9RK>65FFN>IxG~$<MXV2F8cc^=IbDG_Q@-$yb8YN$l<-dy=mLB$EvxMx#4mz1Bg$k@EO%56mZr^nC@cCeES*aM+xPk}HvZ"
    "!k>lAE)Q5=#)bCgUoJ0Q<b3Nt3ZeIOLcSxx5*zgh+4^-h;yflqYLG*1ocV3pz4&fR+pchh@$AC!7}EWOL&IEb^>}gt$3vi#_S4YC;o~L_5the<D=t}_x=1b5cRt}d?#EDbV>u=f?Y2u9@=wb-#^cFpP5Kq|$=4D$AouMQgM5|wDV3!|hG81gTWezXmEWuo)!JWr>Ozi2"
    "SftPn8VW7OI3BX%=YNA3>1~qsV5e7OxK9y^#lV=34Ue@LZ;8T`ZCrDi=|;_+b<z3e9CF}4&E743__T34@I!IR7u#c0mth%X6a~1!M0edo6X8G+g}JF4CRM#Br-~3$`2P2@M@jk(xvD|OOb3I4+iodN1$5D?e##wUa*lPaM`9&C0e6@sxUU=%5GUI3MxVQ&b-j-SUM;nX"
    "r1v-yKs)H6ouRcM?Y#WR&N;C5OY2z6&SM5ECATsJV`FfGeKF+?q8`XT@e?T>1{Y>@5#f8|aO>XSqf=>_*9Qzy?3r+b-SSAAv!O*zB7u(N$E7+l!*+WDmVN`Jj1d6-k3choFKC|(E6O!WGfMu)HX8mz<G-F(_mTK#M(54b1mOIz4b5E!#07rQ!C2wLKyu2ji_ELSU}e|j"
    "-a4~P5Dn0s`(wTl(bA4=uy7Y!yP&ygEjY3r#t?OYmEh!jwj&m<O@_V>3*?1u2hOq<HakA8Bf@Mja88t+-9^3bwvxXgwY$>izS5qr-3)T@7+}`9-UmH`agqh?UNyaW$2HYck3S?zdf3DE!Zw~*Paq$pjIqa`?E|_oq;b?e9Q%4fHW;}d7TEcGedC*Wab`4jLrlGqUZKLe"
    "O#9vivMZ^+iBuXIaB!l$g2j<=EyIOA;Lp8!9<rx|j%ZWVC}Gb<1#e3VCm2UCIvPgbHbPMhKLG+4>p<alGGN{{hiCzZhfLv18RiiMQ3{=+&c*J@^8s!=3oo^$u)gi@uAZ3>hQpUuc~??iP8qSW7+wZ|Sk9xp6H*m4IWfK^qCLQ5i2J+Lck1$vXUZm%d1%KKVMw72M%PRw"
    "A}CJF1WuTqW+T(E)(Qm_Z361Ipm;k@i7J4vfr0I5hPwI(k3~LVEEnoM&yso!Mi@|5-QCeFFBA_io4(jzK?3@QV{XIGkpd4U=W^)_1Ia$M_8JMh)8N)sr-i&VS(4z#19AA+fdhP{2a!O%>VIo>i|k-Ug6{@T&XHIL+9!eExsu|64EY<v6}bN8hQ>;%QUSi*ddM9pi*W0g"
    "N6sr2y`1o7f0N><h_ryy9#P+fgxU{c1@jsAR*|w|Mn-prcP{uZN}oQT1tVS(E_vbMtjW5HQR7;SZ4<O%JWe$roXz~jzbJ6QMNpB?4EHos^~D-7>UWRLkhv_bHr!~%R?Y}1?y>J-;LDwE(2V1md8Q^@7iP4#57_YAIC1G4c@NGFc0@0q9;*eQ?dr?;6$X%t#HKFNr>9j&"
    "qaNPO9P6`~Ct9ztcbxA5ur)5eH`&%U8Ho5A#;k#K&oAiioW`)0hp!O0)V>#Q?VE|J3Vqg)k7IU%jBfOd-W4!o+~agK_rlT7T0zemE<tFB6SIOGIPD-Im$PMYAkulQ3a`1jrd=$2rQq-=ye)V;MHjc^tF#BleMxRNk?Itz@Tr$#&GO8h>`OQ%<JfpS`TXP3q<)m{oO<{t"
    "6#*d*FsHF|ggQ7j-o1T3U$1q4B4dkzE1)iQu-XUmNw=hzbJ{%5NbT#%VMWUbX`Q!2--fiJ?*wSkg@;KBHO;`*aFO-9wBWS%suwK18{>qN-v#hA#Mem%lZmO+=O|$>Ap<u%K~|Qh5%NTEK-BLpPm?k@gsU_lc)2)iiRuhoi@n|VnIkMNnj$^0h1quI3FLU#hnuLGz2G_1"
    "%pmEI56_8(jNB{LsIkRM)JF%BbS?-c>z^RtQxUV<jP;{X$mdhtv<@(K(>a*<@?m&~Sm<4*2Tp>O*mx|9N5EslXoSM{^W44Ja|7azlIPWI-M$r+6a%uFCD2(hdl0_b&sm1FlfAb?S|}>*XQ6gDIyj~>&9NRk?_61wxS2}($+h;9VLg!zWGA<{=$N@i9cnWKzG)K@(&BUJ"
    "RQd%B_4ju}PKl9gEZ)f*xf~a6gOwWB-navm+XQ_ra!+E1F~V+z6Yf-rL@qzm(6U|ejoum91PXPCx!1G>rgSIF?m?O%XIe~aY$7vSi`R_rYal{QF^@=@rV!8wh#xhD7rbeJ+g=KHoj-=s@q?vI8jWrB91_vWTNF*Kq3$dxP;CS7O#3YZYuz`TLR!&oh0%LL?GiPJTfGo5"
    "TrRcWQV2zC6^qRw^q;>-LKguGVr<Nycq8mEJ(%};XE72eCj2hf+N<D9k9}{yHTx^CpU>@|0zXYuIMG3%i%Jv^<}4~ot%!-h;Jg-tFoc$eQUn<Rw4i7*QEHJ*C)hIZ5J(r6m?Q!YT$F;178?AE9A0a?n|kj(oogp8v3Ij`HuG=W$DP}D;3yAfneeK`27+ROwTowI#icYb"
    "NfQ+gk=7v5Q2<03lT>21B+y~BRuX4Hwhbk+nsl0IXwismwVBjGQBg+Nqe^BNn1Yff#F34$MFkZ}q^2uk*rJyaNNuncQ64_`Zr!`Q(EaDXZbujL>c#B$8=)w|mY&yr)g|4-N!=GUYNp&MWL=)odZT@B*ehFk?`@eDY@y*@oL0HXlSI;l=hEw&x|c{eSa!DG7mmR>1q*V7"
    "nkRPX;-uwO7bkn$H0`Z9MuPd<YN;C?>ccSac<61M6T>pv#OzqIi`LxfG+MqTO<Pajg|>rv`gP~OZO4c66;XeFyKq_$nU?6^n<D%kwoWOk9IYmpeyh36`(=6ZFLlCM$dh{>Fi^cMEDfvJuAJC69(DJ-tw)_;sO3}TAotMko>q7V#o~k3Hy9n<>y{#=OdQxV3J`l*O1SQI"
    "HOJuVf@<g4TL*SG53a98p56N)>Ma3W_>_A~UN^R?u|1O7w2IpfX@$P}&^)P40^_ZqvO1*s*rf77Y1Bnj_}o*^Q|@78_uq0bTT*L7uQ4NEa(&H^(Dz(7j>B`cxyNiArj|CSe4prGU<}MV{EeNeBo`#k%T_`<Jj?bu(6);V$gt-V1Obx;#fH3K%)WbW^Rm}!goHx?$PAVS"
    "6JYQ$WE(^dok7jFc<ZV`sH1BXEm00|V_`834!wQtp+Z{j-FGYwBky`}Ez6%|GC8S+1@1PkAH&>Jmk9lV)sBR|SiY0&{%-9j*oGlwbKQN1k+x<+CX8_p@s8geipLeCP|*Y(3DK4G&u>tj6?;L)m3lJHD3K&=gC{`6cflKEweN3^1=I(l4WX?EJ92)9T?@j8iX#*`-1Kd>"
    "3fAJSS0keQC#~E_JYT3MHomgc+J=F7So$0zee{IhiAB6DZJ=v_gh>$4=ZNd<V;G$Bak8Um%k|sihBh}_{J!q6FN*Y)Uv!07(Nuib>=JOMyn)9Xx-Jv)MJUym0rpZ9%j67nAAuQu-yLE{ZTSE`C3lCL9s0gqxRTuV@*+ft-|X(aP<Bi>WV5U8wvRx8X-`lZS6wh-g<!bU"
    "9i=F3*PETes%SsG-b`xw!NEds{2(=^*J0D+uzDFDpI&_ppu+jidAJn(3CCK@ZV$qPmSy657HTddh$v9JB}f)1-bD|5OD;(LOlkJK1}BgdhB4}P-)6e;A6S_X9lRf6$RW{`WH~?-qieTf5~8>>NH+?Kq0rF@ea+pLbZKrIf@vat#sDRsaQ0sNtqwe9Sm_>RxPrV}iOTu4"
    "KR6*0(OO))m%iw3nF`}b&?i4=Zdyw{U}M2!ng=bWUqlNW7{{)BQZvb`;IbyKEdj|PU3q;3p@7qjHGT0+DGz+1_p+L)@L@3~E|ZS}x8P`tgMKLXk0Mpw={@BRo*BuGd9h@WH@z^<JS3NJj@mQCsIhO+kcZ9sMuXbWr-8T4(2h9HLhqsiqPR1;M`1nXM{*Yr0J3&|!8`@`"
    "O1o`iWv!7-Sa}<Fg4p0>VY#u$!?#4J?)6ey&x^lZjUYa$Fh&6+91f)@gY`Vr!{bQ5U;t%+8|+cJ>!i$aC7-lD5)^mp6eiKbdb+vz<z|Q}X8T&V2g#DD8al^$n|q}UF7z>K_AqA0dg+uPJQ$dh?qqmZt3$-aV|LNCfV*UNY(|A|P_2&0y<j20ne*5!%L`499|q%bOUIZr"
    "U}7<$Et<R48v^>C(k99)=efC#1QNh(R=Q;YdURwOA5FqKr1Wvewe(!+e$+3tm9%))WX`}xQA69G4{mOhYrT=g_jl3F_o5<ZkEkr9OJdS?fwdrrU9o$*IZqUg_`C}nDZJCAX~<~Y{fQDjzyQM*b)2uL^O)&5kBsQYQwTQWylK#|<%u=uDjp;ZNHPx{QEZ}vXzPg-*n=Y+"
    "ES~y~#gDt{V9V$Si8q7ljv#ll()gejxGbUjwUJ|Kt$_x~l@~*AM6MDiN@gG9XTs`Mf(5a*38A;w9A>MNtm616^TH9zYhc|uIQ!FyT~Bz{`|Cio+J)};F1epQU%EqhNXBxmCLVZ3Tf;&!kP;5Y!R*<bWQ=~gJ!T5{w(KS@1@=ZZq%Rv>V4H}%OGgvBAdq`}D#{B~&1Qs8"
    "8J=}L@HV96DXkL9Ms^M+K_DU^zrOq69m~0Nd5C4L7MOIG#n2n+tpktB-jCCETx+)I@`U-uqi{DO9O${+Mb|Q&AVU7&DjW-8$7`&?+5F>#YTH5xR$K=^8mi!LYvS!Gj|C^nCmA6+9+PPp=R}rEIB-Yc!Q-s_!fY3zf-Rp26(=^8Ay8-}9r2WP)^F(>B>3A4q5iSFNKJK)"
    "gui9<c<vx}2G2*c1#&r5qPF=6<7m?HwI0mlRG?`!2Q?j@af&e;Y})43g_{a_r|2CJ;jB~w`=hb%nr3j5x=`Un2Ax>kWs3?_F-Ke;Mn$Nl@Zi~Gw(!zBf;r)D3*8rt7&~$iV>`##7+deB>-s)YjBXteZ|nN{d-@-F1pKk~OI&&~+mC9`n)(C><A{c$sXt3MdQ40z`Zdo@"
    "vasd%<*!ISR;%mDaDkiD_$Rs_JhU2a!QR6T!7hulR&kz?zjRLz*u<%8*-YxGbL)Yg19#gD@6E`Wwb<~!jk-O2QM~tNwSx@DHQf~umT3|@yvwwn*RROL`y>KHj)yhYZG;$nA&|}VwYR4PvX&^w9)XaYcL4Ydb1guaBaQCm`@csd%Py3G#U%~aJ>>Gt)1Q1Pf%hfAX&$pI"
    ")^a=H)Va4I56AZHY-um0ov!PLVN((>mmJG|fs7XX`B+2I>i1tLB0dO{e0Bs@z4y%!E@4O7;`KypEz;h{pKrkj>Grz0ekDf=)tx9VbKQmmXEqzX+F@VbQ|@q>VrwoRqlMIV;KXNtRd2NX2>5z%o$NIOk9@I&AEScAr9F6gs9tuSjrFjH55?-oMB$>f#*ZN$*}*48NOy@D"
    "E{KTl7V$i;Rjcz2Iqjc-w8<VH7Qktn>ejX<VWZ`xQgD-l+o8D_J1|-ZH<F)Ab#^tOzelH<-(ZD{0`?ARuTKRIpKcFN-8+j9haA?1>4xhHfx2vJm(;SU?=U|R`MO?nO!*~3Yv3`BO%>>m<{J35gm;Xe0t*VEj!hXHSGBH-O(bjKLyVS$X<vE`P!-%*)C;SD;V3}cZeHh{"
    "MUZg<wc3%wd-}eqotHX$avqNg#1hiuME4$^g?K-_EnbT4o1#9P>Z1CP8@czS)fecEnZPu@h^shxWOv+V#33)tS?CVyckN@tyH+LkJ>G>IUvO0%a8qHk0EexUIE+mLWRt8<GosuB2z>Vp@o%t}JL$$tJA+$osOJoFG!Jy@z0gsv&5A#eQ3?!@Hu*LnHH1)>15s!^+y^@u"
    "_c7pLT5hX^2zl>T&p%@WAJk!H8^3ouHrNP6u>iI!J&YUoCA!zJ+1M|cG9=Fhv7Nu*?ws!s61B^53y}Drx|2y~fQ%xL``rVn<%)yZ$IPF>aKu9C^{o3r1miSs+*bS~FHscOYD-Rj^zTDmu#N8t+#Pt;0{I7yvKMBgMVcBgkKakQPnoL+4?=G8x1D&fgt&2LTKVeCy2YSF"
    "+BS*SYwQ%_XItWm<~fBDGp%Hc?upXQuNr~yh1z}H`b_KA8SXvczHZ}oD7t!+<w+?{PlG-Pyme1{Ig&Pv$MCr3vv9sD8gu#+yy0$I8p`!03^p9%fdXk0&Fkb^eyH8ep2P0XRqNm_-xc~Bq8oa-@31>>QRYu~>T^Db9;*?w9G)JwJVD>FI>;VM^km5NXd`MiIUE&X0WGIF"
    "3o!7tz1@vyO^9_j-h_A)DYtYfj>YF#qek!Hg??h60DJ58nZ}%qZ53}V5<P+~6?esLG{;p+u!nnVyY9Lgg{uZ`?KRGjd>-}33>y}LRFvuED7+zuNbMhM2RKv(SW94M0YYGeBZ1V%rS2%mDF)W@<@BYe5j>TRY88sSE6jS(^Koebxf?LXYm_fu`&&V75~o)i=DaVQ<r#7B"
    "m1>XPX~g39+*K{A@y~KL#1tv&(6-t&bL<yQs2(xt1Em9F$DFJWBGS1-SluSy)q^EQu<KCS;a70k8-Sy$my~pXeh@eaX>+`Y@q1|s(_eTnY~`tV-Cg4JSyk_}Ya@@v4flOI9q5$^81`n3QV2AIki@3ZLh#CghWf-&>Xv@0QR{%XUuJyo3|%EC1kEMF6G4G(`GVC}MS49l"
    "hTz^kp2kN-dz8j_(B;^5vjScqp{Y0(^xH`-_+G^Z`j|&TTZMbk7mzPGrbdTBr)x*Eh+ATls0yL4n0S}-rh^QeLyqxCZfbUBN?10%40;41I8+}{Qyo49&W~WA;~7QxXhZlkG4><o54sl{x#fqCj_;(Wf%}?vO$J)^r_lr-OopED$Gjc#60aaVw#CDz*`@BTVq-QPUqu}D"
    "XDk+Wa2EBs?+_q|9^XqOS~fIIpGi8j_p+u@<5Tma<>>c(@`rS`UZ5kR`u=|QdsU7B@KsG!q_)7p(Z#2KeTKfHd0?6)qAXw`e7z&~J2pc}&A8}z+B<xF5ETMYmO*_6F*~+EYBZ><!sY_by?3v@G4{o42z^}loD1l9GM-An=x~tT7CXJd)>DO<LpwcAsm8*Nv@{YMy|#|W"
    "wUBr$uJ|2TF?#Y5*u-#6yKE6q(AaAr%3Yv$WwL_u+H*^849m7ou8=6?k%p4;{4jkj!~=QgPDW5?Y<nEBWDHefOVmE~WMGFrkF<Qxaa>skzL05=uJ@7C@a+$I7uAAiLEih+Yh`)XY)4Qs<g1hfR(erB_})>1(8BR2f#vt<xaIta8`oR6>JKsa9NBAv1%z($<G%X-*DCFt"
    "b>Q_I-spHq2-}Spqan<7xVVy>;vqdOn@o1pAgACtr3hY>vYpUAn!S2GK!Lc{P;4x0A42=4DnbHS@2hkle)rqHGvZ$L9ng8SpSrd(u~RP6XX=R$&v71ubj(HitZn?mZQzOmebL+1*HvzlZn}csw$_H%2Y7}Y(d5ihn2z3uSY$%YI`CL?ru*8_k`5rA9+a?6dE%a8RJk~O"
    "+&@KZ89JltM*K?mq61bab9&^XMby}zjFDkR`6?4wc0`V<!4Tww5Dm+N&8XC%_g@e*-0H<gy-`LweD&wi*axN>p)cGrsDaY9fgMGKHJ4_!PPb|M*9-z8jne6MX?YXH5u<#T_BhHnhpUlVm?mEiU2DI^10PcgQ~PAZ9YG)|mtor$P`ZxdK$|fjFc1ZTkbqeY2@xt?DS;d$"
    "G}=K>L-3d-(n}a@BnqIAAp}YU8&R|Z3s66BHv=pZ1Q>v1M2!LnLxRx|Aq0X3+UTfZgkh!=7Pj#$6BNtg0>8OTFIXJ0u!cA0hVn+xL}|RzdVsP3pa8D|D3M+=Yg#R8p)F#HCL=}&iHt>SMhT6KQLxnki3q5fiXhggh%_1s+XO^fBO*KyEFY0O154e*Df`hY<%5(tj?L>m"
    "p3~r{J?xgcH8sR+!EDl@N_2FZyLRQ>IfxmL+iQhg+)_T<T;j~rZ5<BevS+Pbp1}_JuWLMb(F%0A?KtD<`9373u9oBxw-1_&8oi80l9$Y@E;CGUfm^`mDuV+i;t21~j#}C;8nI0VcKJxoT+fEe;a4MsFYv-MkRb~Yy6End2=>{WH#i9(z-UxyBmiB4NR4Y5<+c&Ebv81?"
    "hE!Sb)@}(TgI0h^Dl~vV%-|9bU@-_uUrcb}Z7CU;0#Y<ph!m!gs}c+~R1GVkMy_WzF~&{pc*@oUgxCoS(Hg!usU1rrEKP=O7>e2tCjd^o1Q`VGuGggu+gtK^;>kgj=vR7kVEG~wTnaOYAEjEKmSi=em?`y4e9NTy6c&WA`$FeJG|kz?om_ZO>b5u^oe$VBzEJDNbFjCZ"
    "lELqL+zWi2CrHNwwiMf4%h+}}^=hW;ycfWkU4_yIaFLber-0T7-EKIQ17UeP4ct(xQQ8%x1#3%sITa&O=i2k?alSAxehvIU556BXBS~d#<L<j>=Z#*Q9|4cn?|&%cd>&n_I5-FKxT+b<ZeUd3IVU`~rpQTAp$P;u0?9>n%DK&t)dFhm3~ZE8kk(hs*io}BGj)1m*kSB@"
    "<dWD6v5HBBwGZ7iimDQWbdwy3NLFL#PfC&pXn|8H&>;P$;(ZSRXhjJKv*F8lFJ+dCLLfh6%x%$KMu#TPc&cS&Zp6c%VOa3>V`BQnD496%zZ)=~I9Ts@ky6weU)$X~KCpJ?;b6~u>*G6<7l{+(dgSml`p&qqKJjcIw?kUi<8|S@91*WQ0***XU*CQAz)UhR?e!2;iM|=?"
    "E1Mham_XG!CL9dsnsNmjhdBIx+18jlNQ{WALam0roaql*a4b~Z3*!e)pTKNXP=Qn@*p$vq{n!Vav<bxA;PG|@nKm-%#laceHwY^No*#9sQ%0cAPk6Z~Rm9fXu0d*Yi-#sWU0x3f_XJ*o(DHg;g|BG=)p<dnM}Z5G8rXr*Zk~~&ZK{l+y``0f(F-oQN2}*l)wezAzAqO&"
    "v2+D^EO{dLYXP@HSQK8&@XO}#_R(lb6q6flXoPi!AY#n0&+F0N#fvx`KJlAe9uLNiAitFO`0W%dKX;gUcjdTd=<!(_`~U!CY5K=%Pzap;@Zkz?Pg9{s>DVxN9q5!gf7=o?y7_m_+^eqKWs=56?z|k~{1IP~(Q3R5Hlx;YE~8wUR~ktd!BNmXXQQe;@kIsWXoaBh46kQc"
    "X;poGpEXo?Fi#+(j_(z$KOqL3A0OrCo7L$1o(LsdMSKzDeQ>;Dvz&~tMI3nX?@T~DNaNv~5EK?EhKn6uM*6hA>-eyk?l;vN7BoU2pU-sftDJXQM0O~q#TV^K@uS<NzH>=ZIw%*1Az3v?oW)?#vq#6GXT8H}JPX5zsVr4WgAL524khbxTFJLk92n=$L5E_K%P1|9p^sO>"
    "iiy~eQ|H%3<U@3)>|hKSN8TgSGuKU$8r0qtgLe!hPh-6tao%L7<+|1O+v&OeJZlp0wq1|Ibo`^Igo@IUrZQ+Vz7j};dB=|S!D?8@WcWPIf*SM1!}ok~y<z-_FV(N6^RS*gF0jvx5T1~F9uCxH^dWWpop7)<<6wiwhxP;A{aH&c4i6Q3h7nG8gUye+SSvX(zASZ|U({Pc"
    "vBU`c!@D3}!5!oX@P2aB#rAuFvW^hvwiE~z(6-gwcvU(Q{P$AC$n$T30rYHNMAh*3sWvTa!BEd^@kQ%_#HAJ2rG?}4b!0MeyptaDCv%Sj1}1}G`S8X7ljEPH{_A1Geel(#H;$?#!qtrYUo9{vFxh#^E*nz?kCDMK-WDAa=elh3Rywm<gvOiuUr6BaI8|LzL&9)}RG?w*"
    "Z&<8x!JkjPG439>rF;;Ma2_fGhTxp=A9;-?cI`u?dlDk7arSRn0Xjh)BxbwvQEIjzM2Pw@dK!JfV=KddIDirUf3<C)>A^gBby;q$i12)kBDQ-X_RgeMtC)Sj_A-6px3xohbN2(kwlk<9`QN3vd}T(^#izhg<{-ovUq+vZ{ADSI1G#?L>t}XitxkHrq8{+qd-et}Kep74"
    "{#=%swlDKznoN(&hAPsBoYQACyP$EFP;3j65S$wR7IcuCNA28-_?!39V8V$g4A1;8yO5Mn8wiseGakhVR~hlG&$Yddw}(M05R61%v#}O5zMRCKPBxU5ttJn-^msN>hDEzVldrxr<B<l+j)!xaBeJ+L&!eLcC_XNgew>ar%n?gvJGl$NmFnzd8>V_kdI{Ivy+TA+q$}?l"
    "u!R8V4hOTV6X2S)zXPsXX(|C_^TnTBKsK6xmd~+$R^v$4U9JtOT<iD&_up;j^{g(-e4pOf*-uC_2JyLG&(*J@cU%xRTz$ZfRVTPRm_lghOiW3MBqVAFFr>&M4rrZL2E|v^zK6FMnUJhSxQ6QMK59GGpjbYQbhR9^NZ)L55G^4k9fOU^?$&1Nk7SH#pMHSNy3}55cf(#O"
    "o_WDPexF0_ExB8$3XFp1inFUk^gL^3*hJqjOmkZu&`g#Ti_p85RVOQm^&LOeE$*VNTdtY+^`iYgjQTUl^oX8Oz}b&-O<dN7vZyQs7Xl!$y!YBHCxcvbsB#Nyq3Tn|2?+-MsJ&ZwYxzHe7{FS-?lhjW*^?32C-|P^QBMCp)H96FTW|3E6bLvi9xG-N{i9NS1`lGh2UU>%"
    "6g99`d+0f;>6%T0JcNHWL~Gl|NPB}^?y5(xLPv!UPJz_pY(l~<`{VAO2TeU1KO6@jyeRXh(?WAdBQ(Q-Oubo5G&EwAhXQiqEP;wWLkbc$rh2h2I`JUkaDi)1h#<$aa~tL-BJwnb`kqny5t^@B+@A*ZP<62NigDrH%EXd(+r%Vzhi0sF6T>IT96!2a4|LiF6DU+hr=CdU"
    "{S=;|wA5&Jt2DHDC@Z4r+HR<NH2=Q%51=akp&?eSDxQ>ZFzWPP(q)Bb;7}+rR$$P2eJj7vFwVmoH45V~0%3<&Yqp;AL26l8R&~5SEt7aZn)KyC9N~y(d{=9H78r6h&_IeM=OH%AIv?%o@?+)bv4ae$hhTN&hD!X~8gpeFZNLX;ffOb)v3G4f#V?ja6nH+<d;;KfF*yV4"
    "W_h&mtgZ=Pdl8Gfy<}PXZ%gd6>N!sxrV-8PQG?tQY7CWMV)Xj;eZLLU@&!96L0B06TjJP6NeT7%@_pfZ3=hsAf^P?hbxISxs;?0C$P;i!(Sxu@J^KR~7XIkwemxl_Y3lv2m&H1v?1|DbePI5-DBim(n|fO)Qwp$p5c=+QJ8x&fbHf1LvVjDG-fH#Wf&!l58V@&rd4=2g"
    "{i!e~e-P0rh8dU4<qS9RCro+UkTXWp>Zpny`$9Nh3Z8)Y^2}a6eS_m09q9)cF63;x=RZu!4*0}nL|vym7+0*^aeOt+7dPRP-n^vtJ2i`O=QWq?uB+!uS<xn&o})Ta^^mshXPkNDB=2Ke8y$}CVY(qVTndK7wz!kdEK>~-R=4Ana(c5D>>w)Vb-!xq)X&t|fs+HPolPV|"
    "zIIIoaIK+SP4T>(94aJ}d3+BpBf3Y=xb)LZCZBge`55WyA?>TL)U$0g&P^up_3kfQ=I;ZOjqbjnhP7W&{jDy7ll|pO;_xVu(w8j16lO4ld*2U1#LQ!%tWt_kN+XWf2eGsV7+A<aVl_PR^90D7?Jr(?%?%sC?b7?Q5Icnh5r`yT+FW(r@OQ+c!Q2<gW;Nz<XtkQg(U;Lf"
    ")-{#E9vTH*u!09ej<{<E!ogPlK3CnDY3~Jn=jiEoIk5A+Np^L#$vxMnT$+}U(kM`QAu*(>W)r_{YNS?<XKm;KMybTjVMyO>cfj8-*Ic{2K)W30A0(^bmu558q0XD2p6N1!-0Axr?H7xn%=#!WX*XlA-Vdf<vma~GBVh(PhkY|$Y|X`DMB|<t9BV&f>g(6P9+~qcVY$zE"
    "F2%+>V=lPYZRC3TF2vX+GP7IIo(#)jd^A}QVU!thx56IX;RND5T^UQ8u*Ujhfw1Pj6T|T(AmM!x_P0Vqw|9v9`c{6)4pOuw+oPy7dfRLy&|>cg2#Q=-q-}OZA|FK8HCKxsTfAI$H^Jjy1QUG|(J=x>ja9~Q*iMS&C?VkiLq6kO+lRWh&~h3<%?jP^i2@Zh#YYAXtZN6j"
    "@)k+44_`uAjDNSi(`nzjg#?2ap`7stduWCcoyWN#p}yhFSU2w9+zwCkaCJT@*uc{A!W<3emarp<!3t=nm^sd}OXh;KYswW3eMiOQXjX(a3`0)EO5TQGlh2fPpx*s#z2llXdHifVo<ln4okK|NTI%rl3Gcep(af|mrB{s0eH4s);L#9whHM<w9%TnPtXlI4ZZELYqJdS$"
    "&}lGX`k=Looj`<#=vtZ$#;{YeRqnN(-mg>XK(@#^>94jQZNzUL!qBPKw7U78D!@fI)4tR*i@@Yd_pg_Eltc@ivTHl@94vI45Y>o@#mK)UJGQ&-1)i0R5uvZNyK&*!_XHzw6gjx&<(F70af+wO<#aRb>`r<jGCY1tlf|zYtZL+M4V%W#Jvg4Y@gUu+zublEjjM4%7~&RA"
    "us;i(fV4e9D41|87kCgh(iKZ57)REZpuyVsEI#+<L;GujxI4E!*_g@u&(w7b0Nf^tcfo6k+G?@FvDS(pNY@5sr5BWW<95Z7AgSN6Fv{hxOYuQ%_E0>OGfXRc_XM+LpgU4d%ZG=@gj0fpeU6CigUt$M8y=io`_E^;GJAs-10cz&+!*zBI6C+@xB2BSLkCF~Cw3G-dJf1Y"
    "kG5rxv8#PL&w~SBXxHf*$1FHxjoGRla2UELWIVp3Pm$MMBoK7E)5D9|3Ymyow;Ttq2R1QlOHhXPd$6v)6gGoAJZ?9P;KrT?*l0%$#L8PYif5m3`io>a0FxVQ%?~+-SDJlZig~gNkmW8b-gA#xto^~W`#3F#LVVhd+49Ti8x`g!!yOaAvNR-khda(Ka$ZVkS^ab)<9+wN"
    "KJ}}w!K0s07SJD?M7vf&^mSwyjz@y+p!CMffc}QWu<G3%&~i}&3QVg+B`6wtnK3|ae9A!IB|(rEf@GX9Yz?#(VhC+wFZ5!YqzTikAkqur&|synGIUxFk2@!4u?y$eww@1dk1|O|j2Nkk*{oQNDH9bnGZAZOwvu8SMvFxSW*xF)Vk1_=v501fsv}y6po%s%RO<vgIyN;_"
    "lFLAWo&f?dK(ItaXMsM8k8K_^N_nfe%<yMud+w@3ecE#DEF>cGcWC`~isA+?=@e?!$xLl?PLV+T?765Z?`N0TE|SjFlruPCvqMMMdrLuAo6#4=t2+}Nlqpl~I`9<MFF5)>7=44->^W&%<|SDRmh-|YldTguYHLX@WNolmnF6{NRETSQqn!rn9B(&}N{B1!qp3|Nc4v*("
    "#b<L8))w=>waD8HIz5}5_7jr$jjA9{7<Z<W>|7gtiy6HV`vrI{d_ivcMzks<#_3-a<EGvW4JiB`jA@T8C=4LhJu7M4t%K{!k3Ibe%h6Z5SkN({THZY<?*jb85<Rl{pmm{O;d~_do)sZy6T0`Gbr#0sZQj<pHA)OMF83PJ>}PZ574-#8HIUn$MG^XLR1MB5?JIZLLMnQX"
    "j|=V~?z5*4x$JuEJZxuEth&0P(&*ci^LiFN_mn>%F=KT>Z6_vm>$0k?_v5_ZOO@biVp4bFgb41hcDiuOEI9Bu>bXhJj8WLg;hhT2J~_f)kC4?FPSR*}wlXCDM6x6Gr)_NlDpyYWs_oR}R6etqQQ{={go*|e>(D;?Stl3v!f^42pijIHe7F)`t#N$;#A!Q5?J0UN`pQ&T"
    "K6D=l*cDYdm8m|e@-#=04=5zTcRh5gFh>~(6lV3m5tEBX<>VvjuD4zZpnipn)r09}E;M!})%uV%!OCS|7&7RvJb|YCWEpja-Ia>qcI^C^5Sq;pfNNJoJ29c)63HvNP@Jx!$@jqH)cNs98P?y(y!Sx^RZrG1012MBl=hFy#OaiXpijH_TgsEB@`}mrOXuMaJI}~ES9qtO"
    "T~(zCi3B7kSS@&uoI;R<nyRdky=wP3F2J3_M-|U-T0CePYcOJOo@C0Y-;SH5R??b(2?ZXm-vo=_2E;*N)=xW5f#OG}Vm1!i4_?V!8AO{DC2SZmvvE*JGlk)>DBOF=sRt=M%8_3WAn-1@z%0-1uOeBCZ{bzJLfvC=x+CFQ`NN$&_`u$!b!;R`G;`b1jW*mDHgm~d_C$m<"
    "gSuM54pEYgE>^tb&U0!!>E@-LKpt;k+NQdNaDzg2V{$Eu^Kv%;#i3qCuek;A#s&^|6X|!Iljjvf$-B|i+GL_t3GXZval?~ODyP%k?^MET^avi#V*N?D)oeVnQ0@InG;^;GS?zT#9qxlX6ALI`JU!QFZ*Mz+vM&(7v?Qh!b&oEDREy(lobb%#(b_-Bp=j<jLo+DQN6mqX"
    "5i|~b5J=@_yU^=sx}|Voosy5Oz{aPvRTa&`3doJD0~1Mco%3jhkD;IBsI3l|E7!B-5r1JH)3+4wIi+m~`otI07ums~Iq}EQ_FkXs?mTK*>wDr@sdT;qex3gKefQl(@68R(;Q;>J%9UJ3=!S}$h$A@R8-ie<s|b~JeO1Bbw;{rD=Ni-*_k>R>A?!W<-`nJ3{+<Y-#``DJ"
    "oP%q+J4n<VZ{WH>Z;@-^#b2NAEb`^O2FC^VnUcIK!?S5a>l=M;<XZKbLcL7~`^9KG=^7&}7&FJoz*@Mgk=qV3?B{FD?)Skukg_xwIZJDCZoLnw8X6P)f(KsVTy#C!>l_fhH3h4U>yVDpH=6t|{{6V|`QH7}t07Oo)P2zJ#wUY0msf@y1Y!C$&cSNrO5QtELYI0R9)vSk"
    ";=y<*J`KAK4W{Xa!)SYX1DM7pELVmmr7fU)0(^hN@qPE-42iLICv;h7pt}9n($_~C7&uorACA8V79t%#SAPeNgA=XMUt=e-ALVM$^#iG3d4?*vwsq>jJ24&BxR2gjrf;kYee1UxeLmNtdvns$Rr;0W+=6q4JU3{gEG*T9X#|Xp+#C*a@^u4I19)FIwLWJkT?OdL4cKuI"
    ">8#ibS>V#u;>_mk?+FMw?F$)A#2M&ZHu;0>#RTN$0|;tTJ`Fhs5;UdcyjNgBF2S(kx_R<PnwzU5FE2A*B^CF&HoaKbq1nkD9qD>D3KfF5+Guau+v1edBcjKg$So>|owj|D|6l+xsH#;xHC^Xzxa^l^D<Ww@xIE<J>jZH!&cSNnThMhI_3lNN@4IpwNZe<}>ggR}%HBrh"
    ";qbk1iu1#Bd2&pQy_UI5)7?j>r+w)mq-%j7P7R295X>A-Aw@DE!nkT8@FB_YN{yrT-$TfFtsck79pVbE^gZlS_=EFw{_}bT@OW|{WSRD;A!rcR*SQ`#1>q%oMfae(RQvRTEBmil=pP3yeclP%j%+nl0lu(JWWCz1K@Kd=MXE|f8iszKy_EJtbZ5eRPV3#k@_3_t*cWi="
    "o=WS+&CbepY142~xN<Fy_!cxLr#kHMgU{H&#vC}#t4a?o)Hmlo&qvsd6&3g-{D`L0uFMliK8e!$@_!g%dh>+q4b86hhZ}SCjSYw>3YI-vK*LF6cV_)un)3(k?JGidqDbOC?z6^_C&eTfCIs)X&U`$%eb}AV_uklIL}p<1p>axK?{%2;oENr6AfmhoC_w|=NiSCkF12t2"
    "aA{0!L+HZ;<QyOi$1>1jmq4;rZeubd3WawNN|}(9J%;*tIApo)2VKTO5L+kJctaG;t`!7@zENREX@=)nBVGroagwdhpekMWnwCp6=W^eooMVf1*q(5PLIe*zKAL<nfCrVc+fy4~kp{CZ6;#3mzN0r3|8A?gQ1T^p82QItOU&GTBxhL*WE4p#s-A`V@&X-?)qGRvd>XyW"
    "+KHFFY;~s$#`g=N1$fh^*=;=13{Ho=8@cG&*tcJ(cJoVuSG@LNZwAYuM_?OJaQv|Ya4^ArXMNyy#14(-!M^c6JJ7C(!<xW8IVdfcToVE_8XKL?g6b9;70Vo^RFST!#c(qu=w5^eW9uQmAbD5m9_=3VIQ2Paz;HdRn-vK*87}MQRhiv|0#nuA)nxs_((=~X2n|^SnfZ&E"
    "BYv%WbX%M-oTCvw7pmLsw<8OorhvX|R+t&NjO)-o#xMZAXQp%rW|Bj7y#9WL(G5|6ZbH7<jgIT+RM7Ys`&caMvEO&d5hW}Znl&rzz2w}sW=LRXyMmLUb0LYw;$MO@dA5N-b1G%)GQSpqneO>+t;Zbdamxdz)nXIX@Nofolm%ehP!>FrVmY(Uk2xMIS=S&y+Y3pN;RR#K"
    "Of=x#6E?CblU?&8lL&BeX$Z2@!Im4Ce<o}$honcOwArE{`CO6V%4XfW?sCtCt$kcw^XCOHALD&%uQetTA|e{xx54W8#R?SUFf%Cy1}veSBgjQ5;WJ}3_QkPw_A2*U7ZJ;nfnR|5d_43KFqeLQqy2e_a>p!>`Lx$O9sH767NHz9VX7u+Eq_}qn~v}ANFgIsltYPr$T{Gc"
    "O#0$1i%**FNlp%&Npk&&9%k;oeu;|gBDjFzp^iPKI-B=U@0#IY;Gg63&3&mG?vbk>LWLLV35n1u`rtM^v|0ENa?S)mrBc@5?!i?o@OPBhm?FMMjC)Jlw{V#oEfDF$j-V%PFmBYaiAd(nOmI0pko4<jLP}S)HQ~Wh9T(gfB6*U;JM)vUSUL-u``m@%G9DZoFG{RNm#e+U"
    "M&G%^4&#Z$5!SJH6ig84Qw>mCA>5A|Par8hW1e&%OzQ2@HMj+p&OqY~TI?I$zGkOd)Do9r(pYaF;tj8b3b#z1i{Rx8SYXN7VAwMOFmYZ~KfG}|r1{2SXyAm|7O^v)nX!XHDS3n#-Qai8Ua!1!B5WM;c+9y7qnYGZgU%=i$1?;hPef<fWd*EFdqaUO>3n}LFFacGxs;rX"
    "!Cas$Ug$Xz7m3h&9GqTDJ#!YBL?eGjwV?B2+jb(uuZMd%Pbfx(8o21rP0B9(Vo>EhiJ)_-O;>Co`L}xD)0I3}^>bLXvn0o=uQ;u6CnIl&WHI=>u8|Q(C$siGly~CP3ETJQw;q~`IcyOV_bpX&Aulku%N<G3P^)=<-vaaRD~9*Z9NnH7*62k0n-Py@i&|`p(~V!DD~GOU"
    "2p)llihW)YVKdnFskWQ&^HsCBo?-%f*O?w^VOve>tf`mqBrc95;c)vkq;%&O9ETXR#U}CCoh)(;$u7}p<=Jv#2CKZ6FhVjQZ{qiF*Y(t&%EwW8Umm1o-$#y&Zne)-4B-JeIBngu_g;wmHMRQ;6l>o5I2pwjdSz?hMV7=>KiakPJ)Bs)bg#U@PgSa*6xKo^;g?|gNpF<r"
    "58d$A;kk>TguOz62bGS-3~qGYq00t`_U<wD0BP7;-avt5ZjG^I|5CBkk6x*uwl^3F>tAN2mxg@=zHdp0zS)Io7NHNXov5)`C+}=tvsa;n{4j((5I4D%1}nt&#De6yw`ZAVk>PkM0+8+I7u_i%`oyT*AVgD|V0=Oyj`WW18^e(Aw5?p&(dEfiC#Gvd+wk3no|fCO_c^Cj"
    "XT9Qg>>*~F!;pM2^5d|;GS2g$hKw~rhbi`Nt}*+_4!V0b_dN$0pwXyB;F01WVb`YnRq2VNZ&Q%%WHah0oNsCzwYq>hd8mn`WeX=Xp08HL4C{TN#qAq!T4CDnFrw?%&3dQlguVi*x9!yO%r(EvBZ+gnJo=De^{Hr<Seo-1&cbhgUu-O8k<A(?KG91M%#hhZq#fAo{k2E3"
    "(FxHUA9$;4H&BCZK)SseyDxa~JLO9?%-Ipd0`^984@_<|OENt}E$-g+6@sW<`61(?@&tIA*j=50gm_)6FM5TJ>~!-rE6<t*H^gW4h8s?~0J+|41tJM?f~Htp4%&_12+`H`8=EUv*DeBX$md^nGaf8JQ(~Nr2~0tAGz&I4Fw5gPaHZgcU0J>EGmmwc93AU@+8SuRvN~B7"
    "<42wB=;qg5?2etliinlL`&>SRR;w|oaTx@KTLcmKZAM+61Y!Z{>|}Z}!u5z}SSRKzPP$muI`14F1l#sCs7A$nNA!Hxs_qxX66apr0*TRjv>$r2zXtJwF@gk+#o=$?d4-NIU3fcVkRRSIYi=H>_GgLn9`d>Iu<{x{^RG6eB5o&@w925oAa~B!21CGJOnF=}WSOy{nPeN|"
    "<B!GJQ#FzB!6A@^5gf*0yGD^F;}}G#83M)8uxw<OXcLxDArMs}iX@C}v=B9g0rO~^Iar$qK@UwqM1~5gTlfq>Xv0Q`;=zO;g=2Y>uxQ^0ehG_)^$S;V1$jMg{p+xI_BC48+eUzf3~d@STN)s?Oj}@yqKc^7RijL?GmL8+QpHqE8#&ui1jAU_#$dEVuwuk(79&~2=%Q_t"
    "M$R;3k|HSEK@q02RcNXy)Yy!+utkeZ#8YCeH5+A;Dv6@4iy9zg1Q5{z7~4#2X0~{6-vfNxuC&i>Sn8v<dEatIJGRB2c!-Y~y1r9J;5u22QLi9VBrdT!yroFfKO>qCNxfpV<T~zyILWRiX!!;;jds`*A}~wsMudV&+B20FWHiB4VZxl&Pf%-W<2@OUb8E(9sXB?_G&DzQ"
    "=D6+I=GdE$o$B(l#XGBuKHMhDY^<n6Wz{HZ!AvRv8=kP1fa7kXqq2m`ASvX5Eoe?6vun_AS<ew#)`arZP~&4Ep2oB=W!U$m$C%3ydpSlNHNAHPUK7P=0G~M!Vm$G%x`lU)@17p{u4sk@p8ZW`G)}3U662@$lR?El%&?n~d`E7|KdbJViw~%T(9$$6;#9@GYl0|gQ$b~4"
    "!9qe=>fDKs&iU>9Vm0bDfj(j#_QGeQ+7B9_nqBqOIc>4ciymZ`R(>8+-qCpVFs*Q!T7eTcQilpcm`k9k6J(s+j%%f&?`S%zF<o`W_o<{;T`$6g&KR91^&hb7JKbeEN=iaPT}=meYMIwwm&c*LP~v(e+INn=b8GZ<Jad_xt2gS2&CtY`-?SXD5)O~tgKlxb*sQj+Cme&W"
    "cCYsqt|;t~ff^|xpN6(B=z8wC?usN6Jp0@#>y8Gbj==zGk_@(O_Z9VM4XDb)tiFaz+v{8JJUfGJ4k}2b8;v+C?ay6VEwyN3Bxs~G`El;@T?f7bUqzB$5$NbZtf|8Lv!P}6{h;kudBX5ygcgS_9yQ71nto4webcznc8GQQ%gYe!;y}Fk<-n&&5H=^9NaTk+>iAic3B7Na"
    "ddlyNqRrHS<gn&>vwu3%l~m}NtZMviRB|K>z@VeV)BIn3_rvFp+>>1smOoA6pd=t~pY)B+@`W`_E^2iFcZ`Zaxl`UrNG2hHQZ6!Edf+IHD6Q~p>Bl(}T8)P?8PT15IBUlB7!Q4e+>qOmi>Ui%{cUO-aoJ}>LAXKZ4BGHq2rJMitg(#aFB?7bb)m*7eOlc<)id3t93B=3"
    "WQM&BJ8lNQ43v(CRqhQ-wesv_2H%vEz6+G<(dOEDG?`@xMbxIi-In(PeY^8kpbKk&fjmxu<$D=|_mjwCD?{4w(D#w`%qD`KxZNG|{W13RYa^=&@E(C+&h`)Dix0&dkkGO1`o!-Eq&-G#FelF+)o7>?9AAFG#sDq-DcAJ%B!&JD-)f0|xlORwYs=Cz>xtN)*2K2`3)n{U"
    "4SX`5i3yHd&^>YQepiMPAZN1!YeiS~p+#_CheY>!BLo`BC(FNAK<xEZ=C{WZx|hMPfwj+2g?-ns_jkPH`+N5HRM8lyE9jm;@xGOFoEvMyAf>j(OTvcSrFbfJCt{##aawnRl~M{CDl%Nyp$onX3**;0Dun^1Jh4f)=A|)%anaZ7>gfS#CBe<7Vyk1jpAFZgZ*`+Z;8Dtj"
    ">&PR!9_rGchH{Eh;`YMSO-d?*ywP%{oKCtA;4y)eo)y{WH10BPMTWX4kl=;zYjL#SVU<vO#L<a0i`4y)VrJ7&Pv{jpBD8_rgUew15r=bO((?if-s136=hvg&#R4&*&x!mabz%DxVV1R>DtEqdoHHnR+bHGyXpddW(Yw*t*WA}RC>ph#KNo_iTX)Y5&s2B4GS@gfzd{*n"
    "9NqrH@;L0zC=^hK#7<i0n+z1f)|`*pqSR2ak;p*tgrK%HCq1LyM<gs-2CWZYt3$i0$G}V*m+xMjEsks&bo=$edtzdT6Y45h*^9ZP6e^0r?}r$y{k*TZ3|SU(yyWX=T6hTxiqAg`3<FZfe#&WCd9v2Jd0WWmr$X1DO>%tOmyvDt4$Qz&+My9f<6n8YU6>~?kQ2#n96!K="
    "j8i+A4fJ>`w-2hq`@#(X_F{I(LDa?TyO-~~s|G4ZNKYxBCbZt**DPsdKe$!t9--=64ztdXJ!!V4$?}2(z^Q^=Skb=otO@7h3)r3ATnploL{Oo_In+nB+Oi9&1;U{739`w~>skb0P<739(dF#l2behbt&+kAQ+p*FJ@V&~V_@R<;EsyAVptvW{SPGNTXn-BvKu;K&k8)|"
    "Xd8-_b$zxQVMiN*e5T4|8$sh<sq&%kWD-J>Fy@+_dzp`UZy`T1`X7F<FaZxw=)3y;afivl;6F}@_!v`f9*5>3HTnq?Jp2*e56~m0@g?#5$_eN*xMChaOM@X`SOkJ4#OzMAJlej9k*69D8=)3(|80CDTejFPctDyVUlrO9OpTChZ2F&2xo6Lwc^IqQbTM5BihgV@Gm`N5"
    "cR{|Ni?s^}6VS>hq7<5fFnX&6*>H==b?g{z49=yi87G-Op~}=uAi{mT3safkdQP&7`&-ogz*3l5$Wk8Q@LAC9HJq|3iE!g#<GI84JKlP|H&{>@us(+i+_f6m^|6lS4#Hqx9U%hcHhutLetvE|aa&!fo1*lIzZo|?4UwOq!Ka^&AV$aCa-H?#@effvH({95&p<06pOrQ1"
    "&@Vf`VEpPI3}j25Ypb7k<0tx0rJ?B^9(Y?+D%^y8?Sh*?P54;69x8;HjiFb7@G(13srRg(oZq4?liE#vf^~cGZNtU=lTSVC#=`|1xdaY<g-sZjh#;g3O7Eu}Jaii4UEtx@eTMG$*j+HO<?HxJK6wW$tjpSU`_-G$g0N95MzH<#YkPoql};(K&X>3*d)G#07C4!|HR)&$"
    "-1~QsE+FDPPa>e)5yQyk{{i>kem~B?n|I1Q$wu2JWI_bwNqN!)81>5pR5u%~6PSt)IGj~N&$gFJ+QGgUW*vi(4g5UMPnBp~ha8+z*&7^K-;cf-L1Q`CUHiVggMlGMY1UKNPJ^fzybIvNRGdEb%wkU?6gwI3HFfE}A0945cvz76RSw^5I-<JWkl5xAH>cd;^bk!+xUA4{"
    "n=#Gor;ZHIVmGdu#`&re4>5_L@X?|T;xhwc7LJaA%@cDwKX<5LkViocwdj;+t^IVnA!Iltnr?Zn^@Xl7^eyx5=uvU|E3~)iPR49^9YQ|`9p(o0KhJ&)V*`Br&*2&5vwxe9HGA;nWpXG;{QUcXtvWQnp5gegc$_bdq2Bx@TfQ9$;WY0md!Ks-D}w7?o*p|Jg5(5%!u5dP"
    "yEx!WrQLD7=o&*dG|(gryB|jbk7!V28ueGCKptE^S!aeDbSeuQZfQ4{Fz=@zYlE>X?<R=kn<yHrv7wQmZaEXKP7;Sj&y+vbCf4SMU!L+lwg)P9vz5;1<u9(&q*?GV+z1RbNyN9z+wv&il5qylDy-Li=dPRsx*2c62V2lH--f9!oq9r|3qoVB_o9p=if$d`P54~&ECZMw"
    "6=00xb=$h&k*)7qaXLv<6FZKN4PwLO_CCf2A&MJRM7ktTx~T7B#(oUZ_#S>9eP=%lcba$j^aATQ#Hw<!BYYQlFiMXY$M-(z$2VP;Y8$6&S9S%=->zIqY{yM%sPIj9?wbhudCAIQN}eIU1Q08ud)vxSwmR!0&)-YWX0^tgFtS%rR;D2Ira+W}vG`^?sYmXImrT7o9tjJH"
    "FeghC&!OS%1;`#z!1|HmX+^q-(1;t+lllRB9TQq0rQRYM;Pn6)lWreQEk40RrLO!gFj&2B(mgITS=KEq{WRSYD-djf5RG%f>`)<G4~XP$ik3Cg`W<px;N7^Gd$e<ZFDM!tmbPqh;Cm8VFwfK239)-R!(`$-t%?bE#eIT}$ds6fpNyEbB;wmT<7Kw)#U8RxeM=_Dk%eQU"
    "A}uX#4F(G*;SK$e;jV)G9uq{LJc-agz%j_{S2%#1m3|ew7AH5$N9s5s%V$IQ%Ow2XaV^A;yk_eh)>jLY*rDHTU<8r1^>kcIIu!b$_`>>s4vw3y_-j1k^Huf?dhJnEpCiH`K+Wo^$V(3$sCSw;7vn&6x^zKT(>HIeK3!{94=bwd&{o}`n0o8B2MkZx<X#pG=q~r#Uhqo<"
    "Jb0m+QMo!m%DV~Z+jgbFvuyFanmAQOS>+rB@Kubk;Ok}xT{Jd8QNvz#F}s3;${Lq-$fS8)yUwaHS~>JztJCikj}#{JIS+A}l5BBmV_weS5e$$V26^z<WgS2ZuP$OLBgQ;%A6ogkdOUv40!v)C??#2xjU9v(gAU4ZR}HJ$u#8Xlr?z%?2kB9pIpG5J!|1{9&7A&AqO|3a"
    "zFQlqY!H)wP^rZ-nrQwkwG6`PK**ElbF3gn4*siuR@3kx+BXq8Hwbma&RTs1!piLpWa_X%H8UfLldFB~ysmo=qG0-BP$Ui_7qM<y<Q2wha^dPV0s+X=5;tc~x;Ila;5_WCcP6^k9TL_w91uD`68I~<iX(aEdaIh<Sns+=_Yc1CLB)Mx<fMbd!0_QIH_H$y<@Ifd44{WD"
    "m}MID%n^cJ1ru$K@;%+mY90BxFnpC`<mX1XLark2qfqK7Uc=}V+~+5#S2N(xG83-lp|JRX=iR;sM;AjYSwZIR4dqbzygJl@0IX~*iowd>AY=}RUIKZ79L4Nxdmc;)v16ARvE&J@2oR9(apYI<y?5MkQrdrE8c#eBz4LS1-xgD99Yrrq!U_|1E@7&8L%}3smF_mlQlpTQ"
    "u9lAKI-T+LIrCff`YA?>+B8&@0GE3)y^%*Qx;YY_hFcYiI4f2IUjRUe5V>5`>hfj0-uhwp;CP5ODhIm#Jzn-VrMw=+3J(S*_%8(6;#|OC-!x<(=7?m{>v?f7I7*cGu3lajO>YBDdl`h28ll+9B>2I1E91j_k0SR_p4)4R!Qs3Fx(dDgj5&SayT~yf9Ph}Bt~h7Lw3^fv"
    ")R^}=3ztvbIUFmB=d<T^)^bowlej)x_SRK)v9M()&6f37jv_+KxUH0{?M?-QFigW=8wts=q<C9RXRkp#ig9ABZ1;XRd?=;Jb=_fk8}*k@vBt+oNnU=*UQI+E&#)Y2i?B4#w4c8j<yX(&$+&u-VCILl!H-yWQ$d0Ixq&zhd5u=exP&q6!$RXS{E@}ihPAfI-E4vjD$w+M"
    "ktQr!)WQ7g$$025qLW0e@(1_LuzpZ2f=Ks#0x5|3lUZQ?dT#bbdaS_UwJqlGwdrk(LIv-e&j*|KX!;H|BRjmKBxOom51Oz<E%*<<4OnoaH=l7mwk|+Wa$@_p+W8+%<WF*~VT8%nciw8}Y6yWwh4_IGK*~C=$ZSbXnZcPEGtleIGf4+(BFU(vqNtN9A_@eCv4J7G4<kK}"
    "jdG~Mq%ed?4UI`K#37PO5}0HKK<Yz5Sb_*31E-#nSRkY|Y`NJS=DKj-Z+pXf1)lTAvj{%-ec(~TJZO?Aof^@$BW8zLidfC9igUA=rXyO_G*OMQ8x@_LO=-r(Vm31yW|Kyp7I0a?ixO$4V-alR#>E9<rxIGtY+yDq79hb8GXRXu@f8S{RZPTb*yWaU5xVZF;Tg_mAtR6A"
    "$$CL=MB6K^DQwlmXw@q!aEG+g!oWDpFLhRLmP9pNuQeyLE`l2<E6HX11v}at+uY8Zt#;WbLrGN60IlY-!9-m_HxiNc%Ev&eu$-b5X{$!bv`n#?S#11m=B*2X2?qo7W>e6^x?&Oau+@YRh}D@c7Oa*mxN()Bi<+_SW9FpIf<w%E0*`rUcfV+dhJkOf;WJXyf;u-$Q?;>I"
    "<~gOnzd;|!8jGyUD&K5g^`s6ux(?lKx_FD;S@5A(&pe$ah*RM_W*!$?aucI=C>K()CtoMgtxNo;;Nry3CK@;Om(;it6>F8qeWw1-_*CzOI`s|Us4(z5M<QbMIwvBjB^Zq|GBS7!XlN5Byf`RvV$4H(i?(k@tU7%y^ObaY;kQQVv<H>Xm!SiQX6fSlp#I;s38OnS_15vf"
    "H2B2P=by9pe|!CB?NC5t09axM=R=4&)eHwbhai!3GO%toCR4~-U7as3b^(Pcx;$NfAf+|q`b`DPM`C(>pn1glZmczq^Nsbv)VX>NgYL@>=ixsL9BW;&<V)6*z_DRxQ?}UJpd((3+4LzGJ_8}``CHMy17rretuicvs~43`A)K@aK?4d4X&p^8?90X494}{qZ5&=Yjp>ez"
    "V1YVyQV`Fk3?5Pw1m&jq*fyTI(w#VH`(3N_6po7TiVsV|Bz?`-xW_f96ej}3qwuBECL%Wqg0kHiF{2(h_Sv5W?s&F+1?J%yn!8t5JkNMJ+txSDaYIL1M1Er!2lq9TSzw6YecXJ1Flb%J$ZJ^}O)hdv-X)il365|}=NX$nY}<y$N8#uk6Tq=hgE=mtX2$TbBZkrz+GJV2"
    "Q`Wq?+%K~zXMOi&<WN!9JM8OS2oNlWv2}Rb@$LkyT&|{R0w^Itvd5$?q8};TDlgsT*Tt`kLJ{jV))W@Ud%U(Z)*&YHCL|{T^25(5{tpOQyj&0Al92m`2EI|jUFfwX$nT4zyB?E$QVHriOZaSS8w3$+3|lWDh72*CzOTDwUXi}9X0O5f?A-z8zhMKF?t=5L%h0uVUn_#M"
    "x%z(r_tfH9I9ry^8Ete!eHGE+W)kB9*N(UjKw-|cY=eoK@Qw(f`%~R9HQUr5IQ3>L6qVCHG09OMQ|-Bx3Gx@sNukVZ7Jxd3mm$sY`0Ejc?A=3k<X!`)kG2BOjh8fhJB92<2Kc+Oya_j2*t!VAImaN>x6>fgpJ4Ac5<T2n$Q5<8Q`muGC~S0xJ&GP^^%^f~ba97#lMp(8"
    "MK?=;(T0_@wj@p)pQtN5iZ;~Vl@FU2fkmC)1eV65!OB!?e_Pzw&*taF-%S&Yhturv@H5ixb{{z=t=_2(H<9)*0fxAxNt#7t0_@si2A2_s31*;&=^vJQI<KNoN9_EYJFx*N7hcsI--mO+Xkx+x7rwg4NRi?1P);S{{1HL+Zs(tO*`wN8^lW>e{aw?=AH94Uw70`?t=o?k"
    "N&#q2CVgA`0np=(iK5pO*#T_%t@vwqQ%?erY;1K)$jf~m+>C7a=fWknAtW967&%?={0?}$T>IQ2X~ptf5Z|iQgrb95r4;d$A!+Pyb;acbj*%G$2kjpSMEykdd?DS?_H`k7r}UWd1H6hI!RQf&V$zu5c!z`$x#%-(d%f8a=6$^EhQBLcEg+Cr0=lvljm=u{egol<oFn+~"
    "gdvf0<~t_(8?M_?-7j&<-!l)H$UFBglQlxSlTs&nro$!bAA}(|d4b=84|wX^xsEs-NWXY+J;ZBZ)DVt1PK%6lT=h`CKy%~|<CG5scpk0->FZ$}OI39d3I3_?(1b0!B3%5KVZED_D#CQP>9WZS$Z___-%*MghDA`M6(t1)ZkGBdvFK3*C6>@mQ(IJAb_cuR?oz-`;WHW5"
    "%3jnY8bmoH4Nr%Mi#Va@VXsVJvu=jE<R6SK69iimu`MPiMpl60w{{}nb<-ftl_sK<Hu>~;E?wH03|QFy002AA5=rJc?wG$p9XR=5SbGv(<u{91=Vip|RO_knjG__gzZIV6=&K91#qXaS7swtvr}lkvycaDZw1V$nIB;EVZmd9{@TwL!4)mUhxm*SB3G1Qlb`W@qW7q}d"
    "9&DZ^0TjyTgFGTZ8NWwdJ-g1J!4~{`D-@MA$`7F2UhCDg4OU@<o>;~hcO0fJ;Kz#+sb{C{hvuZ|x^fB$v9>tzaF~a<YllQcy@Q@Y=~Y{sQNh#pPt~AdzPQnu_-D&2wGK^tWjG!j5B9Budwee1)EKb~WyoKEz)jDh5Tqa8_<MG$WqJUQ?CV^b(hte`M_d=TP7pSPk2Y0^"
    "`c&Z40);Y%>5YvTTbshEy%s>V;Cc!{JS9D7j3ZnWVDzeHThDbm*8K+NK-ULp25rbEj)K)df2W%JbBprY@!zosqUr;+VItUjt*jq<Jzl2+TfEXUu7S1;#|=h>AVn3X1F<_Wiu;Ki8@TPIzPaT$(a5|kG{ip0=;Mvo#h+1C(GEQD1r%x-+V}Ex9;Js9a`tcEy2IJ<n&^xi"
    "k{9yx-3=?7)>ZPjHKz$l3G3yy;S&@H1I4;I{4tEw=;Y{=y(IbkKI$kxyslG&54l9VoMNO%XAnv_?hJOBcg4OVH@SOO-$c{~F27{Pxep(5N9O9uNmwiyj1Q6_YNjO<1TOoOGs6U1TE-duwmWpmB8vB<3V0p~LpGuDSiNV%UY>mFBZGDBfZP#^s@xKZaPZN=l!x_cbCF>q"
    "x3x~c6IWOr5hXsMRPNaZPrzV1TT_C;B7?rr^W!<1By%k~3ZcAiax}px@g7;`x^>~vx^QlX&oC+wvJ7gc)9F<2sWV0+Sks-h<WJW+t^Fg04d>2|o-^+L=zyCFG$Ha%M@?nhnp?-~@BxDp4CnSziO7^|gYE`@zRe!<5<eX)KLCOG)%^1Fb`hc1U3bI^$EsTSIs~3xhB_QM"
    "=vg3_(NVEkfw_Sq@z=(@TVxyPRZjYvBOG{FxW&GZ8yMUFOJRjyfr|RwhvY(R9`O#w4tMk-7t$cSHp-DvsSYDD(FcEv0^ehO>tri-xZrj~4n`Hzg45{B-@}gCOAP`W@L`=gjh6(|3DjUCV%uOz5AzdjdT56V>vdp;YPR`&&3Zhk@3&gv{dRM&2we?wU@#_+G_2{3xD=@S"
    "*yMfg3iZu%Ko)kPFT;)(e)CbxBFxwH=t&1F;$e>}V<EjIa-p#tN*s!<xL{<Z>G{X*$k<|}w>KL%S3YG|@Kv@@;x*wtLF@y>4l`rOFg}A%&$}|?9eb;>?gn+_L1t=o7Ar>W71?NY1&ozC@T}i?B1po0Uwa6dj{-dxCz@dClM-?`>iVxn*ld@Q*oAl$_d=SPkh_TwDcwWc"
    "r&>2|a1s~e7#TOg!(O%WtDNYAj^4s?YW0tB)Oh&=aChx*$LQqo$wi!?hgBV-y=hfh{Di$V?ec8YNYssq=Oe(5*MPn5Lu!XGa6s6fiMb?1Q?+OHs?h?a+w$m4V}v715*O+oRJKr+o$pGpnMTG~i#Al69zR%o`>IUi$T@k*@Q|8R6OUe%;6$z87kwUwEqQ2$Yt?uOTr$^|"
    "-W$QwJqja(EnTIB@U2&wE8Ltt8V6F?DjapD#QM8^8;^B#ILJy8LUWD}a9)gW+o|DD<|#sp5nCnC2{pyx_`>^v<nUSx2fnfP4a0ze6?I67CqEZ3$kgpgM~m(sP7*6|a(3~cN<9(u2>8TvRm8Xm?B6p(7S5uJhmo+fX1hOZUxFy!aw@lWk)1K54%D3oj7><=xU|#PV#kkl"
    "w&w^Lu7{{EDjUcY!TVeH2@Fk(n$?UB`t>HcHag)QPu$VmUQBF2ofbFkG#jW$w9y<!7(McAor2)S2Ffpe?zngybhy%Pwt44PnobJ`3J@}?IF;~+LFwS@B+dvS)M+o&y;$|;-V8Qid#ka?6Yr;MC&LG!J}^`4+OXU+o%Hbw+dRrp&@)b&t>_=LUdPNAVeO`SvdQJSs9|*P"
    "+vv@{x5~D%s_UT1J%TOB>0BxTbjX9-sL(aH`r+79<~5=11B6%|pJSnsNv79i%=tEMK))7K%>u@oeLC-}gV{)@^OGF=L*3<!bA5$ok=xSx@SwXYDZ34XE{-gXi4ZPr_SofPSz~-nrH_5$4U?}#h;#RODS5fr=rS6vX{N5rb=MtPU>j0o8?c^yFd*Q|8n7%G>BvG^W}V{w"
    "l8DOjWmeb_qIMvvjxV*CJjVo(m)_I8l&3Cy!#xyZdBN-zJrpIQ9Eu7pwe3)sxFvS=`Nng89ziqMpN`ECXhGkma)fSW76$lBQa#@6;CU^?znYx7!Te)<9cQXxLGem}{HKU4?4#4FjJeaE3ZC*?9tCp_!%uiA=LJm8!sN$m7TZJGzDY|(y$9&sr0rrcmVlVM5nai<(D90B"
    "JKfIJ$2m%b3`GVC4RI&6^iIQQU0(-b$Ct7@V!7`6y4{y8`iBpu(EmiS-%Gym)ctzS1+jI_g)|rIJKom=?zFqfK$|Xzp}!l&tGhD1<Z%XC0F57cs<^~-rBT7rNKt!8*x?wkx*ZDZvrw|`7v57o6j<KnL+oVb`W@TIgFf|Z?GH2B4aiw8SctEd_6ohm5y|0+F_#n(<9;3R"
    "Q{BQy<gO#m2_=PLGMNe6916|{4`KQ08y>UxtJF6mR~2L^ckfstxf=1v?R(_tteeVHVDvcMN-@0n=aL^&yoQzN;Srvy=P3;G_O{A9E@91h&zcgN=9*$J<}IMXrB|3N$nI?W1FqryEs7c&ji|Eg-nH%W$c%O+@qV0iO7zvv@3`5xRXHT@ncaOufrO2zTqzDUK=uNWAtlDf"
    "AI6pA1><JE2sH(|--|?pofqPAJS6g8-m|tBbb5{V!`Euh?3HkMSSgUA%s}o{m{Rd5X>hg}PX&8Xs0(hpK4NHb#%f!|0qq9)h}UBLesdgcA=Zc`i2E!%k*bc~1l)S1we4`kJ1i@O*DGf2)-)W?TyMe+9LJ(Oevl%|X~}aQ&x8L8W8lW1k!(2(P`|`NYC!#BWFQF8X$ADu"
    "7R9Vrw@_Hll<N|*wt)u&rYzHlGRrWOh(Qa>xu*`B(iI1YZi{5u+!BKqZGeIVDg}i?#n=omRmjhNPb`h}wIyF1&1`z?U$ph_mZ?3lqYTO~_7n&3Klq?R5QHRozs3KmP$47P{yz`+PiLaY0b}|2zw0O<5We&H{C~UW|5yGZ_5S9+>OZ)?S^v#;H-r#<nAiLuFZh^}K+>uU"
    "Kp{$?g(@^EqC|)zNQwvjh=0Ndh#)Ap^Z%Xq|Ihb*x(`lt>Pq;8pttSThg?>~Y-!h7J-gW8@*iX=#I*X|eTG_nZK=AmhT@7@2a~yGP{dHL9iHrPJ{583yB%!@*K%NMn?ro(A{k)1N!#Gu)~vIRXK_c%hKM2yIK4;SmNJuk)oIBE&rV-@QCn$S+70ZAnS0(|wB4w=?m6Nm"
    "Gn@CEt&Kp@vol*->am-+Ghq-`+--CbDT04ezj&r3bK9nIru)L0d}8mn>{1P;$V*!JTc?f*7uE=gLrA_`M9g0~s`qIIF3{)L8Y@m6ck+mDqvb{hJhDik(ZQN<h8i5Wb@DxCxu>zMhrft#(xaQ1=f^Sh^zD$oQrc*$cekDg){#xM$rc&RWJ9WktI<3W*-VdZchI|`Qt=zx"
    "3=O<Oixbm>=cF)vdT_xD8Dq|P8)e}Ug!X2A!(N!|T4<XP30*rOUHr-<fsT0c&jVQ#J{?ZfZp&E6GQCR#!p84nWp%5)IXdn8(={3y8^?K(FWt5`)M-KGM8NkKjy>)49dBqQ*7Z8`<0pzftlGDFqpq7@RX(w};rNdgf=k8W*yB<{YNB_aY;L9qflo%^yNsJ?_OYcjfNP!M"
    "Y15}8YC*i-P0{z!C^(7LV>=6$i4fTt>zm$<!C;Gez0K{EW@91I2XWUPK<X+x#IbVu5z*ZH+SqI{PIHtN1)~jLp*q8AAqSa;_W<KU7F@@6UM`6VYohh*3}ffgD?=s&Lw!BY(!U0qpI58t1@c(a2;gQK9+RVTpA07IaS(YmiE}CU7j@OWEYCdJCoWsE=9ixk(0KTmdnn1r"
    "xo|ckwkAV_qwZzoRx<~_4vP_vNYRpsym)waco?X4jykNyh&m8J)_a(ySwf6xdzDh^8haGR8iZ)Wz{4A~;XA4zBx&Zk^DK>s9`BZ&vBV&sGx~=zK5Y28PFR5<4_pzPP+G6Hs&H9Rk!(UEDPY3Fft=^uXsm8Wcs(9Su{QzruIUrqcin0=T0<@;Byxk)Mydq!qWELa;#D@{"
    "`;x|dSl26a^m?PjLj1`lh38p<C>EguXhi9};x2d`CZt=eMBM`hZ;%}C-1}2ZUZWAHhk&!p&c;O{FusjwN|e?rw#!007wQRF;v+4cXjnBwjHyQ3@cG3cbLfSHjQPX5wa)i*-7yUe?%j0}t#frBHl9}gSzL0@q+Im~9s=ZCre2Id;Gpt-*`anRCw-QQe+{ibo#nB9<>*9-"
    "fa;sE$y|DFvBgo&FS!~I)JB@E_uPfbg6tq;`$oQ{)}A{yHX$`4feJ&Aov@kT0(D~>&~Ari)ohB4X>R1iuM|IoCOZePW5YcNdNr6N^%xQF1!2!<E{ybzF|rJ5)9(i?*lHI=KB4SwS8BWJ=E)C(gguN0NSoH(In&_@KeeNh`O0|`8Rv`U*7?KefpwgNW}Q|APJH)a!|p_y"
    "gHo6cx)m+qgPP?i3KOxQnajHk@|L??hUr@duwo4U>fY86`hLiB(&@3gT_I?ASS@M-m>TiF28RHb20I4%k1AMzd|XTzHVxCmK<E>^cn#0q?8^P9qxX+Nt0B<EGV+xLEAv``e8#(iIf1<geFqxF#hOjHd4YO2h%%^t=_}hBJ$pLMHiaa278FVP;~Q}I(vhewu=D80h}`F>"
    "`Npl&%MHkW`KwL`rmtQvCjG(FbR3LU<konB(I`O3x;61%Y>!A$4O?13uN^T=G%{921}Es)*U*Wk8tDw-D}oOJi#G<5@re`3lMgq8XSiQzJ*IL&$B&h(;+9}O*;hAa=K$ZDGhK>KoYKpLJdN}#`wcZmUs`;dGwUfIn6OUL)dPX*Z0k&gz<E?HYTSoZd!HSWeB#hQLcIhF"
    "DordB19Hq*=y1joyt&&U+A{R~zTiW91avvx7}dYIj^~`Q!BG;*+QxL=Q@S~e!n}k`nCGVG=g#1Fnme&2NlbE6xv*y)G0m-^@tHGmm!PB-E1itT9QF6ZdI-NXQThCm$P1C_t-~Yi&R7`83weJEOdy~{cdcx9%v)9pIT>5t8E=0+3`rdM$7AgqOoyq^;Cq+`!#FmFn-Ids"
    "6)Jk|#tlH1s`J{Ar7~F1Yo02EZ5z2aPL(!_8@1XSb#{u5oDQY)p~i{aRvc3q0%Z|Hhw9=h!&ZIH9dm9Ls&&WPmr+94q>d;_9rSKTMZ)Pkqo`W-P3Zh6N{kiYLv~@~FulwcHeGwjOd-@g_&E!>8;yu@qxBBIG<s0xE_xhXk6jKCZYjId^tRg`6|l%YqgF~?!;SCMJu8l4"
    "S9O;6d2tfyGWU`0bsPskxos3~30vac!%)R={)-lau0yydZDVwA14GIy31g2#ERWdr%eQ@RlVdBGo*eVWx{Sco^;2cJ5_7}92GY78qny=Hr20aT)6SE23aBGLLiwC7-Lh>EB=ED2M++sLgaagWa8^)UoN?A0z(Wb|1vpB=+M{n--V2C8=irrHb>M=twgx&i4b*W5p`Nlr"
    "V?JCI$vvjayFVtTM!x2*tZQbukLl=l;47hndlH5;aYe~y3D;|F@1a(N2~En5@%m2Za%FHlV_4m8(GPHm`bneOql>zFKF>!=IYOG_6QQl-O@!|4vs~Ht&K=zlnOrqPV+`SRlyhxfdcOh|VX*hOVA#9nsdYKk<19sCY(Tv-Dq5fwjxlX}TeYZeFR`Ff@cJ9Bf?_aBQYRk7"
    "R?_7CZLoru*?imzS1%#(cfo6RPBizv9)^b|R5*dE&10p_$n(e8e`dA1og$=-0=uB)XNsx?Fi)RhMdv(ILt1?D1k;9)cc$$9x7E&FVMwEf1v<kp>RGi7wRrWngT~D?_q{I#VtMA)g5x-RD6E_=&)2<qc+PDk+Tdq%8mGIpkp7+*A>#tPsBqm0Lfl$!<EU}ZvrU~`by|G("
    "#dBx&`gj=x5|rGbw#BpbXh>nWPgI!mg_{c2DBF#`D6oHW!@!q%k-pEUVco}z?TfxcFg~2ol8ual=1<#to&(o}FfSSU)Zdu&5r+-0N50uQ8}_w3evS?bU}V)HVoUD}D->b2@tVFhu~M4^8oukHv2((TCs4S2sMS4qZnPcU@H^{jbU6tBL7Z$SbYkds62pg09`YCLIKPVT"
    "d*iz;C{vqoVc^n1pyMRHize;+eb#%7iP3Mb+E@(6gjeT7>6n89B?q_mP2QV{uI}&a-%o&vK?XlU2BBs=D?#`dMP@4_aO6#Qgg3a@wPRz0(D64266=Yn?u|E<ExD@KLlhz2youfEa^u=yXoIy1-&_X`;`gvgvGO_;RP^Ah&?C-cJf_>~^XFm`fvk}@`p>j1ZUS!xnhM9X"
    "=wo&40oZGId#s}C!NhdH^H|OnDe8uMT$UN$D_oN}#18D<Zq~Bmr-kO(k8Qqs8M7UM!-^70Jg9sm#3u9jzB>Xz2L@PQ9U6Vj0!tiLN?%d#*P}G*Hie~ynQ&Koy77QVC|*)+jRSK_JofLy-*v0sF9V?rlTpbv!5L!1uhR4<t0oRZ2O32bh9kQP!Zd*>@*q!6U1}xzdgrI;"
    ";r7H*b6aDo>~yRy+z1OIm%HoC_{p2WV+}3D)N1`h#aPfX@o@2alr4m6XHh*Mgr3yxhd2p6lQig!7mn)M1gxo%o+|b&#CRU6La(pLzB(H8t0s6Ri8OZH(A**Paox*;30CGs`EO00$k6a&Y*ZlNr_8f3`__}>*zB5QoeS-@^(s&r4RKU<3iHLB$4;{Pf`>@6TD&yCQO(qf"
    "2}N3y$cs$hRfT)n?d7!%Hl~)rK=b#+1GzYEf*jc*yWJ0D7)j@K;O^G`IQPBEj3Ci1PegDt6rtYz;^~cAR<5&;sQcKKV6#bEuq+<mUk4OX-RMw=_^5S5uQORD6^8;$!j_ex@|LDXuoa123GIonj$^OSm2Vk4!2*g{c_eG>qpGUvuEF=m^Z<DR#0^G*0_O8Y2Sm5RCx4`1"
    "j{8|Fp=)+EK-ah7(yjWEGB&>yZbpRkr(Wew#9+`_`LugtgktbVVpGj5V+@el6TPEC)tFdOJ&e_B-Wk7Khfh#t56FRQK32(2z4Z-;L4C<fTeHB#2~WePxB7e6m|5D^y2p}H?D|4NC@FIZ(r=%Iy^luNgs6;-Sa~ag1$H$081(hgz9`LvECQ??SWsgGY+jfoj{O8IZ+yq%"
    "c&VWNK8p9ckG0)tBv7K}z{&vdYP|aGRQ<tK%d#4Qq2CFx!=aOchQY%*@IL*7Zz6hmT^>ykNW$p@gMQ@kIqfz%jcTF-2U5fGEIH$v-SCsh1#<l7tyPWlO5L@>)d}S&u1f|>G?N8>LC#K_rk^<Nwz+W|V<b+4B4~tiz_{q-$BQFD^#LdBq+0u}sUT_H>*#UpMPRcVEZ0;Q"
    "LvaQNm^Cj^)DL%_R$+Vhl((_7?)-~@yl~7tb%AQ7hI-Sy+m9*5HHOX<y|dh@-xGoOoCFL;N4*X2ISVm6fmIBbZH?qJ=G|abC|_md`W^d)pJ=9hlE&Hxtm}G58eL>hb<xAJjej9UV=&6$J5QG8@c@LpgB?KA2hHPmbVY}N+8tD%5VJNsKP8nC2Kjv^4j!fH2W?1i5Rx{>"
    "*9*XFjdQxE&gYs?PTk(1-{MH-;G0V;z3e`XERi#+>_3(xf`wQoAzpTT3**?Jb>UTvHlgS%2EpSiCqJ_xE@zDN`cc<PVX>!qjI&oB913bPTeJ7EJbu`Lol*)0HXL%z1NxJ?3ULtQ!g%+Od$bT&Xhv&U>vs4RdKYGVDB{0&M&zou(cYM-D_c{~g-?F-AlQsf)_mIsW!qAr"
    "TG2<KKTP{}Bi|~;c`CWnMrWV4yFweAE!Q_FE_=GEsu{-yquzP<2RA0sUYJHu-15}7b4OAvCU1H`qn07Hry4G3&cmzdPLwdE$bL^j+24%=gFyq`aolowyKruoR!1CN^RjqLv$F)C^^uk}W~~t$?o5h(nn|eb*8GOddlhiZ51f961(>h626#@)^|!vq7T>)aOyPe&;s3P%"
    ">n&sNzcczm{fXuMI>+o^E=3a7K~?^bSxs+swnJt8A{XqR*#wrVs}U`Z2#(e<xo2ELsF+maUB_~Y^iPG;Eq2c1Z31M4W)0=9V|=DOSe_A~W}U`^)60JvcFo1FalEguWIV^a8yef^vmP{1Mn#?UM@=_IkcpMV4x=9oK{^o5cAMpOGCPEq^cR1C<n6)=&1_YfBvSWcIeMtV"
    "JTH38V)mZ94mRAE6+<J!hI~dsBU^Z**S7SUo_s;V9nigBepG&oOEmV*GeFkd+%mduIUAxC(di@<@}0=c21V5KgtZaPqO9my+QGAg9T^Oy+0C}LMvj}s@T`YMl5GHeV3f?ONV=_%)(J}{y3kQ0y;MkBUZdjs9(U>+XGlAU-W7qwdClF#xZv%_Lcq;<Q+hL0tZ{zYnB6dK"
    "*R(+ymrVDl;b|3uT|s9;aPiR!i12f6VJDw@&*rn|n@13h$4>Z5*Og53nZFovsWiBzA*A=*`BH`_HaZ>&NEB2Iz;Lzf<SX|x#m2!$O+zAcfpweJ4g%ob7nP*sAny2(9JPnhUcqLypglM>b22N+9!2TA(owcbl?&}`Qs^s2z19o7FCF0ZUdYvgKt$rpAd&tktGS$GfbNk5"
    "T<=G^LvOnol7i9gd1(I7X%FDa+$gUamBJ!#Lu0m41G$d`7X{j_L-2Owlg4TqkaZ;pX4ldcKJ@4+=ubtC-?6E$yNWeTJNp?~{KGSva)k;wn;VP>ItvaX)5UL%n&Z@);7j&{+wpoFMjmT#J2jf^zdRIZWpW*azE?Ig;V2FTm5LF*Ad**=8yzVo^F!{Ar|!HqcE>s0RWpxl"
    "3*iisuKPo{0|^~y=hMacgVAYx9&TpmUDYx{r!cq85n~Wco6DAW-!&50nANYldVWw+%?d-#n9UG8Kb&`Wp<ayxvM*F;wjYw!8g0RMXlLJD7174A;ajUO_4h@tjW$i;m@g;G(7q2VE9IPTYf~H)`o>BsgIh@Ed*Ga5L98LoBMx^y@Yv8PCc8FRC^ZG=39G}m@i=y<co+MA"
    "3x7{ED|l_O?D1q42K6UFi6qveiAY~KvzX%~@_r076300Oz|vg_?2kqIyiXR=A=6s)A*%=${sfVycRqEw!NYwLhfI*=98g*9ZjmDnUa<o@nebqzoh)Sucsvj|o{Hd23t8$8i!~N>6>>5hZCPMRle2U;4;3ydi;?LCBcD2;Y>1qViz^!H4V|cN(Z{~1<9A9a+v=~Qfo}Gf"
    "_k`~Dv04S;*&>zR-6N32KWzM=fb|ES^`9et0!=$<Ns}FY_P6I@eh9EH3WlMeW_ULFBU|ru`Fn~ntX=`*eF6<!FD<MWhm>$z*zR#DB92fHsR`tJN>cVw)JLDPeANc7n(~E78Us@r74A-u^1U(&-eZweHcTVV59tr+>1lR!x9xU@i05mrxjXbT2G*x{-iVWBTS8mjsM-q$"
    "gM(<Ntc)HjzULVrd5E>Ro(11vPh>B=E4z?z)kw%xkW+`QxotHfG3-5<J7A({oN@)@RgW&oGq?oqCwD#|Zv>&<hV~+71kV++#-4uK{Chp>$><?#)Xt{KO|mgjgZ5EQp*VZ?N4f0z2KWbb<POeMZ8KhRO%(&bgh(jSQJ83$5`TwkTSjDP^b|&@EsWE6Is(fME?3ECxmZj<"
    ">3bRl9@aO@qP8d<w-p1}B6l_;q|rvk&s(`r8#9sFBeXI}D!-A%7<!EZUMpwa_Jl(O92!xZZ*y8yIwie=5zu&DW;Z&FhrnY{klTUT95jMrkQ6YZfo<*RX))0TO#wNm=Bt5jSW+h8+-2e+kf4iN?tRMbk$_{v(FZcTchwCA-%H))13+^6^FYM;AYYGTiZfAR!ye>H?_VWy"
    "q!6rx>%+1r(RDYgiLALTu_JKgO~5LoG7JoBx1Ve$O*f0#YKM_jk8YLb6^HVQ2pSh5y5mEUk)4h=c1K@^v%>E-V}G)>GUVv}r_tt>3~l^kq#i*bedis)4hR>dtlqx2gYLTnJ?igXy|8}-94IWbu=PtFZO16YK<`u$lyKG2?*^?diyjpn@ZQ6YWP<T^dFVY5ZaW=zLIT*k"
    "d3}!Gp*aLRuZbPCu5m;}^!VhG-pCpw-B{)DY;mMt0wE-Kuh-i<J<Lt+BfJl-G>wB7zl^I`L#|9z&a6XU6a@_8Ev*H?TY@z;5b@M@6WqCoq1{q2Z117u$Gpr;2qtydx(@@W%&IX0ND3Hxnk%yUeqsU3bMv10(;e2-XB5Dx!w4R(1Fg6`IXJxu<{LYw?jI3A<OeEi(?N4h"
    "sh+>5LsBWe)VH6Wo$tn@h4DwjR;A$F_l5Z}?@w@G<U`vRmwdyB`?(%^Y=Z@r^<!|>yUpw-1wG!tKsXN}o%9^zXXwuGlA7+MAxFO7dv$yWjYp)32icEf<?v{Cr0^vk1h+H;ZUOgNeu>`|qXwnr(Y-<KbYX#uOVnLJkaK68;fdp=jvz)mmaI4s(*qUnpv6J>Y$>N`2iYSr"
    "8;cKvtdd=u?>Rd5!wOJ(=Ya)_b)R*C4o{A`c*vsIFIKTHMKaNUKF+n0&3uoq;@Cv=Huoa>zWErHOI!txN8Y~SLE*Ee>ac?CI4UwD^j!%Hp}uPM95S=fM>4v;_nss;oeuH5b7YqRZa!i;(B!>)Oj)dKJ<xUyJi6yxEZ=Xud2bInzYl!|V76<i<PeM?Le8B~Qw^C2(>R_3"
    "pEx~dvma1KUvGMnXUy_(!9oqFY0|q+<vQ76;Ba^))Jp~QX?}F}!#MUgLvjRzOWxD&4O9Y%Qt8v8x<4*^v-Fm<p40WCpB<3DIu_jL*9no??OgTmc!vy>-i3&4v&0T<<}wLLD)%ThSuEB@T3!p4y$c6(BPKiEch!}~#kw}q<2NDQyX$3A>v;H$6owIns@cez)k_uc9O&)1"
    "sMFev_R7||ud8l^9xr0M3#F7_GmFD-NcO(qVrkU`qitw9>TR0mg+=0rUzZqGY)D8!9t<Xv#W;HKKYA80-@6wOIWu!@wM*qLi5qUGFM(Kjy$pk8WI(jy;(9l@;MToKl7k7TT7BHleCxFfJFbZ@J(N?H+j?lBZ9u908;2SiQPso_ZD5jpzhJofQ}7`%-9&BEx*HGcY~yrW"
    "b`E*V$l%DxUqRlj4ct?c?sENeCGh6ogINn-by%<^zREZhacGASSlk+e)z7Ecl>OOI(THdlVs)#HC?)Via~wX>SAn=h*DIsjd&dn2pvMM7FeM3s9HE|M^CCDAq<h896NBKy^2xr_>+*OgPl+Re1hE%|*LM!bko;1t)j>Q(1e)8@GglK6rSR%JrO@v}pKBdK((#I9y?c*H"
    "P&_=2-Vd#_Q_&>6HpwxRBM@0JLmBQ+L~BEy9s2=nS6aFQk&jhK$Vu}gcTC}kr-I~{98jBm83uce+LH-b<u3Ya-1e?}4YSVNi(a7ey?kz|83@4@G=c^qhnPwY5r!hc%wxXFZ`ujk6^>xEED`TaZ|`>*!@#A}sK)$mc|OkrM)390?LW8VdFcrc!0AdU(oDh1(rC|vn{Nry"
    "uUNCJMs}y$!af;x_shqoF)ChA>+T#?3Iwaj=GV$+ha}1u>8U-55!W(5FUuaCM7eUlH18(0>27q$>sQVp^_C~mDSgR9E{5&sA7_Y&frItwb35N~X&Q4~5Rs$yC0|Oros|#@SwTSTo#^$wWiC8N(LjWZiE(rEtM-2ALEVJ1vG1Ez<m0_vD(EI4sFmd>1$_dgk6hB1eqPY@"
    "AS-hn2SktvvyTIO_rBCvq`YK~`vG)&syTXb$>&|;ftADjjkosufQ*Y{!#NV{{2Lhj_eSk`qxDSChNZBuzgSOV#AU+{jg<3MIjmb|J-KwFFo8k{737I$FgHRTI0|?zT{FQhbHHNMF>W1wJ?MzBspWyMyYQ=fan275xII>|qpoGjoas>SIrQIx0~N#$VD*q!(3pgJF~=S4"
    "&eAD)%|EO#UaTJYHqDcHu?>Nexft5j5qZ=o_IuhABfF>cMRjN7rH39n@alLv@#G>-65wq?)_WQ}H28l?t!Q!s{jXK3(mO!Y<#jdcIvx2)VH!dgIG66l*m34<#2V>tI62A9xan$st2ObXBJ>eT(;#P~)aM*mdkN0LR;z5!Bn`D*C(P*>X!0YXo2$V4Hc_^5L?{qOeXXt$"
    "C1pa0)|6)aIi!NojbF8`;c=Rp-fyZTIkDmVQP)gv$3Z8C0XaHGG3~yc;ar$%8@o(`nc8~yNX@O7$@nPL&bTKz2)kYStQ<pyAYptT*OJZ+p;tQskYz0upI|LKOCfo3;-#A1@M+FBp=t&ic4S+2<9MQc<|gxOGrEPH3f{N#Z9G^HcRCN|L8XrC?*`85T`k)9C&t|wlUH8b"
    "pL8{(2vzroASLWH#oTD?U8oC0&m9Y^l`TG(w@f5%{pks<ju~y0RK|2tTo#?$Mz!M!URLdcbWqu=2Kgrpm7#O3;G0?tT~{a1i*Ca8PYC9Nt~cCi@}oBjLC+#bP-yYrMpU~Rna39+k}b}T4{o47hVQE5$*H%xUXF8N$F`iPmkZ6kcU~8**MRoPqgE@v2yaIReA*Ci0-5)+"
    "?;N9ByN?YBo&v$p=YHxgA<ns_x~JakPj{sty*a7D!12_A8jIku4Gu7SFJae*9_o30jKDRpZjAEs#jjvBbdPxk?%s{*!pNS;g21E-I9MahBIt`f9MU5MfzhuoJRKgvIC^W|#})jy-gMdmJjJH49rH%p*V*f`<Gy=)`+d8U9%GXYEw%9!C<Te7*vIo5n@)$Z%uz>_!!Xvw"
    "-FQ0SF9}`RuSJ7F0IW)Q)S{Q8FdmpohR~cYyTMB%ggM~!f#4yn<vBxIlV75?p?D5;Agi+}%OW7ybP;q^YnJoIDQqkZG9yP+f#}Bltodi90&ivy<c`QrpPdI+6WwtkHuA>D6f29NQaIh1J%_%x+m-B^$yjb!kNCa=V1MP`-FnUK|55JqB9cutJT*M2Pc`30uEj@ViD^HI"
    "=O+SWh1}_*7g&6=E$TRuyL#-$9u!L}YU_KX`=op8M|SZ_H`nf@XEyY&%)@Sa>e5tng6S7LN>m(}x0kL(F+h{V<dG9)#mfhU31nwIvc+Z=G1RQ)(XCz)PkAz4RV7`!2wcZ#4Q-IX>Xb<pmY+KAV+w1zjD3lgL6f4tvtu30wah?TCpjlRgx~NU8lgGEho5Y=i3_ThsFAKm"
    "G$RX4<H@Bpcy`_z=a?KQZD8ecK3ctwXcwW>uxOeYjxS`1LOC#Ry;$y~3>($Ig;3VkpryX+h1hp{v1FP)HFR=cLev)XP|<`D8zP>%s;f$uo7%E2w%tWHkT7&=6>87)^n}|<(fzfVYkb7tyk|@!V)=y{7xsBU_ak6~;rPK4h6th)l4rs<D%CKOWW+M7uW{XY`#~d0i#5@)"
    "!>vv_98?_FDSLPKW|H7@-X&1qON1c<fbzc73WNChM(MN2<l0vd5qE~V9AZ>%4$9W!CASTe;HZNXTHSQ}w(?`|b3!6_TzDSs^|*(%``o-bM9lC+6ybqw2SE*(s>q25Iv_jTBGQH5Xmf2RUX!jU;<0@=Ma=98<X3Y7<<~IxcP|)1Q|}1kv%v81SLYn{*cHO^?px=^1wm$h"
    "oodZ%8@KVTYfd*!u0N39;Tn|)N%8eeQxwenN)A5Npg5gCl^A2q*U_AUM2#?4-s5CIir1msC2h%mZy8qF1sIN?&$BA3HIWIZO~`SIyin@}jpn)4PCXVES)gy}A{mMv&HlMw^lXnKqSKbXLVNN;JE<Q^&P&m%=@w(XjTejOvOo)*uHmG`Znk=4(xNesFOqW{?jx(|+QJJ4"
    "`S+TKrk+clEg!z8D8v(ze4&9dH|znegc?PjTxI>CGvSlsNlyBR;sN5cy>{7;OLw~D{mFrKI=w#YLAx%-+`yL@5~Ls^WV;~oO5F~J&{vui(AdzLrUcS$H^F`6LLu4@0>3%DYQje+6@Ju~<rcnnfzLj-9@M`LC_by33jbdA9*l9kNEaX~5{=B}NRjVp_g^{%;A-XlB3nE-"
    "Yz~f(l+l6wQ_X}Cpmgo+4)L@NZlTi%$S&vJLhp1tXbr(+;Ci5g>vOJhjeg=SX)}4Us+ovUs}pz#!o$Xi{7CN9D=8o!4pu_TKm=ajJ?)M_(%_=f@MtaG>V|s0WG?g+?w&4}${4=OzGpZ+Eo2=D!TX)Q>pPs+UNxf7EzFk1Fz3~SOoL^sfdE3UwlUz|_M2o(Dt=6;zKe7b"
    "tx&H?!0!31Ih8<Jdj|n^;)VA|hQ|85h#mWvtmeZk&N)!IP1KX;pU74_Jo4D%tmSXMFp<n_mj<n=`X;_j&a@%h7&yVjt|!zC)Fs)cM3~-?QIzqI-);*+&F8KQC~>wAq4l_Stk+~73q43U*UEtH^d7+hooomlwXM&0d%N_;;Gx{g#~Yo?1~d@IBzs7<M(g0S<ML}guJCk@"
    "T>66}%4ax!$R)F{cYh>iVGZ<PaNcQa>3!z<$QQIGApKh?qF}#AaB-Tgu|$f}TX6N_655&E%NVA2I#7=dT{o{E+kCzTeR#O_^^49Icv7Tz{volpQ+~*tjrR}2GJVbLu1su`p3#ydxzqavgIM3Mn1P_I5jhqd*4B0+lVhF5c(i%Rl4VDfI_p``a}M8d^={;}q426ly}^5^"
    ">CCHhpxESGuLYi>-hHZ1ba@mgy>Q{@nT$E9(5nX-;rpiYT?UtqVLD+)M$;PfHtaK5SYxgYIGh-jbxkk01OWrWMM`tLBCM1Sp89q;!2J#u+*gRMuZO`*2ynEvUc1iV8-=Ez*q<H=8>bpT)au_s$w!9i<lhag<@7b|(2-EYJc&+O-v$NGz26Gy!`H8L<lR58`XBCnZ}Na}"
    "XF+Go1=BCR@dsGw5!oIvWPwH&_0`_(StEpNv3{EHjWi86-i{3B=04v(fr0{Gx-Tu3xbC_aY&{#AxfP9fLLVDKiB@#ZAO|77XkU0am%*`i(B9CW2c`}@NoRjv%)!@KN4btw3bxv19NZ4a8{Li!2@546JeFffVcc~0R*g3q3)mWs@#n-7?Tc+<4J{831i~r}b<mw5S2oh?"
    "prOQFCtbt4d4!FlCEm|HoH&5Y&fbB#u2PN$qC)e*fnhJ658XJn22eCwK&5*o@LzCxG?puZ?2uUNeIl0*g-Eeo=KN@&vCQvgCZsN-sZX@5@034$T-xZLq@L@HF26G1!i>UCU|5WIf<}W6al(WK-U*F}ReC$C+<NH)z3G)TEw~1uuOVUSMxZi#4tB$b1JX5vRJoik+)r@$"
    "c?X+FIoGVXJ41IM)MsBX>a}i}4W+~8bQ;#cV(TPvlZtCJ;`tm(*=eiZ9f)Cr1R_4vd3E6Xg(;q;>q1qc;?p6AkTB@)oyNj*9o#;)#22`($a4Zupu^y+FXlj&D$%;VBP!)M=--<vczOz&Qg5Oxc?Y{9V{rQwuaxj9-6C9!*WI`zZjA)=SnRF&z$YFH?$~z=Y~K2qifJq6"
    "8|X(eWnw76LnVU7f@*6z#zPY{VbFoIY4X=05t|*Fww3iLiuKl~?aeI`P_gcf;}Vmwc`(uFQiFk(IrGKko{VR3@OM4rtP<YnL`Ny`b@a$BbFa$w{hgD$V=sFOMw@t?=pJ9t7BN8Ybpq-!6}i%Ph>DsN<ssKX#)C7xq>hv$b;3UU1Q(w;V48A1qv%A9M}d%gWgIIw?>Fjh"
    "T2P`huwh;J9X0J|ta$XD_Yvn*y*!*sjdr)=D9<g{RnUd!fIU)QR1*h52k_UFbaz1Ss<!~=TYhB8$bu2jiRX&;xxZqY8xCpU(Wn=(Il5r=&Dr%@1}^KvvJBsjni30I%o&U857ZnHWD9k2)8hNBdcOwyuPfcu3zn6BmWFgqLAtyI;&7W|+D49!SJwh;N+b(yzhJL|H(nM*"
    "Pw8g-(I0#GUJ>VZF?)Xj_rTHgJ|}$T8P(wgeCgy@F`aj4lei1x*P-Lg`Y^m*1;S4EG7DWiv2az5SeZ13Jc|zb=+U%yp+!Cwh;+Wtl9WMrKA}doG^}>jxdeH9-Th}So*L$jg>1}&?ER~sJTFM&l2GUuxR&;HnDAHj3qf$Fh804{flQ|$gL_tB$6QnoS!0X7i@u<R@t~mn"
    "=s0U`m1HDvTDDGGW-=qr2|WXC%;9v7;Yd<&RgpXh&K^$-riD0~+KbJKWgcG=;<5AR=Hw}jeK4>fJD;b+J>Pe><7264G9Lsn4{xtra4UBGci21|2eIDg*WW@N4}Bit^OulHN?!YeKD!08@Zn9}8+Ix+?MJ;B47f%cRqfX3b?DnVI4Ne+-1@$6ZmK)iK3=bRs}LRB9?4YF"
    "!4#7Br{H@d4T$cyG9RaLP-nU+-qDSfp+^BOYL=y(+l#r*eTdodNO8+?J@~o`#4S$!2$koM(2=n@Fy<KhMp_Nec$NKRN88=+s-d*to<_38?3Xa1`{%{OA4a?-Lg*sUye(N%w*?-vzPZqph2~?8o)r78;oTJhB6a};sO>O&7xm7>$f?@>Z}#GOFW~qmyL)m;>dm-7xIE;s"
    ")Lr->=KYjISQ|<?VEFDtf}Ev+e_5!w4=xW%U3qD8``5l_&3`ws`-wtl$5q6}SGHS>^bn~hVM>7cTIFUqlOe&WL_E;W>+f^H_eOJ_34vY&^q6srxES1mh$!nFJy?D~87CVm5Z<bSAViEs$C0BKyo9j^9m?95r)fQ&>{bvFEjBx38&7#DY<pi{iR4+zYwFl><nNB%`SqU>"
    "kZO$*blx@F&X?3PNM$fKCxLyC;E~iJPjz_9oBD@1I8MF!)8b82bSl?;X@R{+)9QWoXygK`5Tjz5J+^(x+wWY%_oWY286IvL&7CTO4dN%}wclPB1p3!>PuIicGN&sWmn@_pv#IZEOG~IoAl%5vYedw6YQ{B->Vxu`)!N=NQCe#ydB=N<gmIy>#W9X;hnJP?dY>VS)LmFH"
    "8$IlTw^h7R;GKxoqnEM)LOyGJuMHSG#$pRjp^TyoFf0-F!ywq^a-+~At|ziP(3zeZA%WrFxy{07hqo|!*NBIT!s3HHsiqDF#<zw%w#Da~!)IHJYa(QXt=QQ{<Hl$zwK;vKWaFkG(Bj1tH<xkfKMz{{;S4PuOmnurY}lW<TorNh(qd~|m)amn4}`qhp)+z@RmpzESTWTM"
    "Y)T1BkSVo$$t6Fp#|9{|lDSRsf$*-uj|Wh$AzE-x#k>MF@t)q0S&qQ%a^s?z;2)lzokT7(1*3|>b7^G067|Jyj`GGwFDASr#c24lAzHL34|^J4NI7n7cI<|ir;;@*GG**8L%%QBGI;2ypAI3DE*LF!b#u^%cb$R`AaLBD53YM|m%}YMAe_FED1n@6M|SaIyrR#@t)^bz"
    "OUt)0=);SX!iW>7RtSi3v4^p4OPhNgx!1P<>4ey;?#kp`gEktW&MhT-Q=7rz(KuuE9D{{;Y%wJk9l51Z!K*$E(XMy7CO6*gJ;NM5>uL9BM2oC*YHHn3CyLlbBCf(9C$6QBJ}Ta%7Q}%2Mm>qRArnG~cXiCw<#*KEp8U)c)Fz+f!My@-<1eM;TR%n;GiP|3jtvfO4xGa+"
    "^6OjRaaO`1`IE`bg0s?hL@*Stgf7v?Tf<PB)+C7ZLkpKYpv3&pXbxT9960fYA5QTLOF|IAn7M`RzQw?PQibNr9Or=R$R&QTz5@u27@Fd*TxM|IDyYkYjv%qf5NsDgh)N!azPLkhUTE!lt?|j{35M-L)j)juhIx9V4cNHb4H<mXP`T#B=p^R7=<<Yy3cBnecyK)C*9%6?"
    "%V991O<LU?GD3Rd;zM(W`OjpJcx0x<4LcsQ>*O%cv?0zME_A)+>6_CVea2g9JMdaH!O+RfiF2>d;rj{n9)BrJ+n<|Qf08+vY^syr-!}D~??Ad;O8dKPq#S0flT#Jcb~Z88r7@-5?C+-6qAOd@>rIU;B6mA4u#K{7d9>$Qy4qIA>P_x=(%9r=uhCYy93qX%uEfL<?20%Z"
    "PjL{}ed&x4A8`i?dYRyDHC%H@Xm`4x=<#inx^_JfSHmpobUIAM8f<G6H2qBAmQ}1z1E~Dva2QM8%|zJFgXmL87u?zR9Mw7RDNJRSBsX$~k(Zwk!Nw;|>O%zK*>#>f$^>N5IAt-h9TYdgLPG<7Sn9N+kQg16q7Pf{pG3we9CFlo(|cj3`gU&e+vIfqbBY8B(;z-of~goR"
    "LbThVR{h%-^*Bxj(Ne+v<DE}v_qi%gbtZ<!OOHQzHQM)~H=W!2o=}yc5PaLu-DasiF(wqCc)oDZRKC7^kzZ54ED=*v`rX`B*jQ8?co_!c$MuMSq}%59x4)?8d+2$Qx%L*QkCg#zm`4@CHySZsx?*8&H5~&?yc>#=<A)h>vm5tJG>s+2iyduQ@n6jZ8XH;#JEA??oLVSb"
    "sRd9pm!1gK!6v25O%{FP9kd{Y#(}3UK^RDb+>da>!EaJH30s54J8t^Bp<_}Y!uH$MK|D5iJ{b*K3-3wlyQUzXOx!V!hwy>0=F#4C7_dwyf;u;oV6}Ya4?Ji<Q_V%91l_P2i05>M1$y|SVO<1MpC^qx!q0I;EJW|2^qbXL$`F3AiWl0@;N+4<`3D8zk9i``ZmFH~M@l5m"
    "#XEp(-Uu>Sa8R0X_oGhO-^q3KhL`#THH{sO-pvzARAIuAf|0<$;rFBB*}IGGt$SBo54J>LT=#xIK@^bODq9Neu7vN+mJYie9T(%Zp~1{F7T;~j$CXEf8DDV`vq>UDw_VrV-t^FV65$^yH9TLC1(1kuex+dCPWAR@9u^mUoZ3bp;sP_7c%2RX#v;?vV@BHo!z3vS-2>{o"
    "j2z}uKbgk4*%!6fhJteN)V1tG<Y+A4z1;g%<QbQdIHXApJZI7;6eU`++&k|XPO8eYA_@p6c-fIu;F4Jfmu|WD&^4XetZD1*W&-ZZmy?s%M1N#GO_;3veHZ9A<@$u74hVi8a6r)E@eJ=e&N52xVPsl!oIUI~b-z`aSzuiQCz)_mJ*Vo*iT9sfer*}f2Dz_}14v-_lh>;{"
    "HsDh3>ztzcN_n4D5QH0%+;OXb>km0&T%>SagL5p5$hqVVET%ii;PF+2KKZXNn}l-@qr(w~@4PfalY)Wbv0)K`KGonv?k8=ct2X19(`_Ah%!nPs!}ND^u|H=Ha5Qy+4(meGM=KSU-#^?ps~T&81e625a6*cnYMOZCT8LDx`zoD=OD|w~^2SmQYYO{^9pELz6Gvv7)1wjA"
    "-mWpk?+(V!Y?prDqqE6u4kx>I8?}Wt&~8qG<2VkfBK!1Ce4R^YzH$`xZPCUgco~V{b$4&&1X1K0R?d8KL0U(P8K@i*Cw{)kE^(Q{jbY>v6xB|nK6FZ1AXF}ga=B?^QOd2jzgc{Mgqy1GVtdis?0F5y=y={caBJs*AzP#n2>7(^a}M7L8$ULZg(2~M#WwHEmjfdT%60VP"
    ";eQrSg2)I9-iI{z6hV)%-<+mfSGMyHYC28!@tqIRGG}_IU%A){Fb{J)eL>+CmO46YABZ1-nw)H%M^OvD3OaIYIX-l8<aH+Y8x!CbpHYh4vOFZMLXkd8v&RR==8sEySm0|84}(Vj)w-}7=E#_P0-^iNJ7cxC1nY@r<fGDQe%jO4<~udqu8%tG_$Q5a24zrN2qih-!9Fls"
    "akcVYV8o%1Z?Y%GsU&P7P$g_Ci#IFiko60pLnYU7ApDD|&j%qJ4rt;j^<n#+4-Mw&LDER4A>Q|q&U;o3a89`QWG7NB!H)VG{fwJtK%qKSH<#zSzCPWqHu|xq3Te5s1sri3INzhe{(%WGz-MUTaMZU?&Fji1YsgPXYL(sRArLBdKKDf_jRQ4qD^fa>1vS@)9*|l{)u9dy"
    "MjI2Z2i^5HDY0nfjFUyU)6RDkEq5{bAlZ^=K+iaD2p7cIspV4djbZs>AH&;G!F)#x!NHH9`)z^8qBd>>5~AphshE_PTdNYQj%YF;OeKRu5yk~El3uE$Y#(Ex!f<(Hf~}xyj`%;kZal**{lslE8T3fCAf6lK42-;oVJ4$hwHC^JQJy(9rxw#7#p>=7gb45*oyUB+I6<i@"
    "(PP8Scia%_t`uF1^=N^Mv0#MX0aVys6K|mGDUAjTeN^g}^|;n=aLilSM>G*R49NRFSq1G*t9<djD?fpJm*V)=k43=}p~bI(pf~IA62XzUrSlB{+zF4T3m(5DtLpAMJdx@f3-N*;4eD6WyCqT27EgP_92yo5WVw;#;SCPdKDzOtC}RFpyW^t!yk!P_7Hw`eEUTBOjyv3_"
    "BZ5I;X~TTmZcTblTQ&_g^Pd|P2LwT=Ul!*H(ok$Dg^Ovn??-)w!$5y1LCraH&Y2W~bYoDn;E&gxJ%i{W8?_BGt>9|@QN4Se*As@~^g6;b*lzhyXnF0$SVg1r=*{qaZQ+*~B@+fhj_=~+LfrO>>&7#>PVGJGO%^+kH*R&pA;FYJ5}O@`b=)aEYlI5{y7>1jY%X`aG0MQ*"
    "+lCIM!%BD89*v#5Bbh{i!v?I{8Ak`WJIiYE^^LKzMLn5G!~#pH<@a7$&{uuV!v)SqLAH8tLyX@T3_=AxIMV!{#7G;77tM5mK9c&18(h~$Qtm8Zl9JfKi-UvDFgWcNL1iyizjaN=p}o-R9D(nAExv@F@Os{=N4sm$a&Y+#&Eg_?d5M>HyNk=_+YQ}N<;Dn>k4h_xFQ;D?"
    "as*Wa?z`pa)G1Tum&O-1zPusXl^3sYrSpSw+-mylA#U^{UVh5a8L`p6pex6;dnRvWp6^k3%1akA{XBWSj}H~msmtF}eFjglg4IM0f-Q<h)4p%#tNCD*(LA1`8nGO$c>wM&n$ODoHwI_9ovG@O@Wu<kSpkIkf@!@8OJ+Jw4rZGyy|Su!r%JyNpvaNpF3GU>G346$=Mol_"
    "fZXG=daUc7(N}VJd=3_jIf{gL2yD?|gZzD=n~}M?9A)n4kSltTP0rj^)ipA7D?=m)uA=cVsSqGNYWMGClum_&-_|^PDMIkEX2jv#;uJga7;|Nh6AOIR?0AZWhDFfWGmuZ~!J<o)vyLe7ERGL(qcN1$^!*S!g*-K^Ui+E`HJM|F*El<981RF~=?9n^q05X&P`Ny^nx9=2"
    "a_-#;z~p$hb?8xiQpRLcktW{uVMI3o+DE5dw;J?~1!-9^kA|MGJ)zBkP`cTBKI-a2eH?h?EsA;_8`X%ecVMer+I0k~?euU-g$+-ZuS9!yx7<TAj{+$S@y-Po3ON6CkfFx}Y|8<O`Fm@!n>WjN-MoZuDz~O59KNqkDE)3X8Saui?VW<qjp^w9RWH)yO^D9m-vf@{y6=MZ"
    "<38nG9hN+sz;Qxvpo~WtPz}4}$kg<>Mv@E5weXa$BUr^1Oiq0zxP9m_m1<oeMXcC7#C7>K)dM{|4_<EjpqOij4xDm9^z4BG6E;QaTaF)aL(CLV=HqE960y?Z79k~Uc{?trkZ^Oi4b$hYDHnp|An@co-5c}mbDbR92Rrc7@za%i<;#r(^xAwwc}ff**-7L4ebU|fbxrIM"
    ";DG`7c4Ccjl7XKnjQ1(Y37s#MR7|MQ<l~RCW@pOd)Hk-6usJ!uH;gFt7tA0KF)K<WB9!R7JD`ehmVPu=(<|L>rC{>x#JTp!;PG;9<#^E3i=bk)>xW0@p`1({1HB-B2lOhdD9<rjC7)x@XtenDV>uzZWQ@Fox9ap3jB8%;e4jwq7QSluST;v6$Le~M31+rL$|pl;{u=1O"
    "Ib!&qDD}{FxvcK=CYph6x0z?&at0#9-+?Ljs$-~aV-Ld2PzHiN)=w|Xfyb$MTaTgw-vrmD5AA!UpKGqF&4>_X4vLv21nyi3oPLejFVrlr?kCLWTrgLz3+c#+hVL2sMw4h*MVez*thnY_j9WMbUFP|?qYCD^6ZW2-*jtScEVNQ#YBD2;8@o&UhpTFci$U8JoqH3u-sT&;"
    "i*c{7%WGdm?H`PlTSLHVA+}qOjLI}l=$kpepal~X*ip$)Ot8Kl&u2OzXi*KE>Lt(%lAVVguWytJN&F0~%N%PV<^;mNbVz-?qVK38f;pgUbnmn>cE!+&K%Pc>;GU9-tQb)iCUlcJsHfhK6UA9QnC7P4Gmxub^dnE(lViu1&EDskf{mq%lkGA|Q3h0BSJmXx2<{nNk5j_U"
    "SgYgkc)Mdt4`a)tElmeO7TW|wp|(2x-bpnduS}V3fwj_N9WnEKAj03b-xeJ^=?0*?jJ2FG^a($hl3D&O15Jqi*Uw`)2sD4O<nfjd+CjR*_V5RL^ZjK1YrB!;6rx>)6fIB|T^;ZvM90}DcZ=bQfP2=@eVs`Q8?A_nDKmVo3cKB~Fg*v&M$8)TNnDL2rqm;lFw^(9r<V|%"
    "5A^GiRnVNaj41Q{u_Uz*X2WjRY;mj!8y4}w=Li?u^Bo7(_=VxC+K+N^yhw$E5wh-@>zl3h!C{BIJ&{${9zAQ@j<hp+0|QYg3A0E;IDS2l%(&ToWZGBd7M_S7JmDXc7D?si2f?T=&hK6t#EBkQ?6$%1H_&4AH*2Htl1Q$F=xxxieQyQ2((7@xhVNm$*pU&k6RvE>jQ*v4"
    "7-z19j^|$yV}7#m#FQ0h>p;q7ZdZdo=sk>m;m*YloBAp}?eTSss2V}+^aNh8&IG>cj?B^PXcSZp*@w$TVAWV^p>!jB(>T#y`&|%&AkRqnw<X0g&}tp-Y)$p4WM?Cfamu*TXUWJedf^T%gyi<Lz7%{F#-!w0OR2wvD+TJWGUs>F=kdBX4Sb4>rKfEn`vbQfw=F@p+0kgK"
    "vD&uidEAqNKI<_+=)z_ss$+`p<s3apw$XAs3$C)a0W8GxQ46wOu;d?St;yBg+10bDj<M98)KNsHPAnPI)$e;{;sXy9mz-T^JA0&9Cg(H9ax<xY_7oQxdVMQAA*7n-cs0<iuGR8RHp?GlwrxT^*JY&xgGTU!Iu2tab!*&+{uv*jkU6F&tGt}T-KP<A^HC4nB>i#gs}42B"
    "K}tdr^hWA+4+z4s<KBbQQf@~bnt6xcy`4o3Y(CVu2Za~8lX5i=jzFr7<q9{JL2tghlj|IGKeW@}MaJ=tm5KPA2Nwav(QT%ci|*xnTH_G%Sxk-PD^6@;@4<eC4<BErC)gsi&srGM<-xsu#80oRve*bUOuxMg@R0Oye7=UI?nd{+;lvKw_+e7ZS&RE;T)hBf+4Frl?Ru{k"
    "oEY_?x<RjwgkW{dUu&1MO>m=Ja)81M=J1*OQBAiJ6Ox)c2s0D!KC6kqwk_McpAr;GyvX9E6UTaKr<4N&ub}T-k!Cxa(T-tjgVxZ>qr{eR-nh`xg7BfkD_Tan3mLKUKCWDMq&MH4jgmMFPf$$rnqCP@bVK>HC1yfyyJz(31!;yC8)=1L_NlF!(ey3HW{*M4v|CE7=O3#)"
    "+b~ln1!|hv%$V>iR`Kmco(+0<{eA{DwUGyX#4RbWkB?1FHlw4MevcquY!ZXOXgsnxO}aG-UJxI6mi>+BW}%b>FLvW+&L<;~UI!bs)#*n!C*auj98*9;LGkYTaTQzWQr9xW!_0M{V6u)aL2v5BFQd?7wTxDq-WwSrm`JBq9?-j&p*diTdWL}x3L0bL9Y89D-A6mNde!Vc"
    "8Dfu*8kl#7Tb|Uv9>Wn~20*^yzdh)?fN8|f2G#U#h{v*g)!5%<mW1&M0MuFravqoYvimtbh#hn)8(qteNZ%Cv^q*R9(3T`nr{Z6JevAjl=7)>Yx2PrB!s=;Z^bFMeAKy<PB$%%QM{-xnLb&3tyS}C_xAZ+sXKY}N1V0abH#>2o68@QWI0x<vu)zXKvd}K^Wku1b-*_Rc"
    "C?K4!SBQw-OGJVS!R_Ajm8~$nSIFKNT;dOC$2uZH&$K<t9YO@>&ryVy_3eZn(}}*v+(9Z5+}=t3Rq|(u%@Fuaq1PD&36+I2gqSsYzR(p@i<=3><Pi?)7p>>huWyfF`KGx^)7VlPC)MA)@NOERh-V$Q?)_A*CRk=9#*W5Y)vgomI#~$5z^A`;8DojUTKB2K=VPu4z4a!>"
    "3r!7ot`5=&p}Q>0D<gUl808#fO}laSHDX-LfqjpdS{h3U6K86fn7z@bmU-rV^HeqM4N#XpB@L|vo4c${BZHgX=W;hefH5p=yy7b#(E+?A_wPrfKL(BR#vU<)f(HZB);C#%k+_&nF1;hry~Mv7^E@rd8ZGtrdJuR(FuolHNm%KWf*oNL@Wl8@F@3RI9@(wBa2znrTU>-i"
    "i1E&iGSdR5Sr=~s5izZA-Z}B-JnM{tR7>BRnWq!67%XM|epnd}>sZ%ve2DKxy%=%P<r1YvEr{wXxgfpgm@T;U3b-0oB$zp_2&)`@?K(T+2;<73<yqTDwj${9b;7y30c843vQ*5aSw&oN{52iO%%5?!N0+fUDhKIU9?^P%gDYgB!{rm&?3#hPet9T(P$qq|?lHNaAX4<w"
    "Cxa3#>_?~3<@)PU15L)Mf$Y9Tc<~=aUmJBqA5R@rHida+7|&b~9zpiBBVC>b+x*Eek`7*P=Fqm8jG?bYw3pFd*jm{0$nf;fzE1}`u|tcop{{PA&vfHrd0`Xd3~{I>cqL5^CdQw0=e^if-#tm1)e&MJ(Q5jRWnVNR-Eei-Fq8(UolMP6xt9FFsS-sghMpXUuK4DAuw=SR"
    ";)w7Uq6{|!SiaB(Z52CfPYThTGK~l{5-Y1MgxG2hVwlWv;>v}1a#$DK50sp0rW6S~QGG$B>zWbvkE&g^cc|rpgZpjw6E9b<pUZE739cVFLAW*dg>nd8sHGLaC>Fd5zF66giH%o#87b5^+)tX6Ww+}igHDIylJ6!H-3B}D8-$o|HgTG?5<3sH_aqNF@-friX>5^mnq|kY"
    "vpv5GBh?3CY%&{UGgvv?a@L(kSDwb49vduzm^hMV)}x4<DYER)(G_qF*6HIw_oB@riQ@|DtmnaQws@R&W?8HujJfgib(bd=HN9-NA!ybNsL3`&fwC%hj*PO6T9Lz(lsOYWfuC1VgkN=X!n0>?77`Tw7CbCLc|-(<#hf_mc*Q%vyM6b&)4@1r!n#20F?dcNP@|i?4`X?e"
    "+uGiBu$gsGc!2~TaRms^C|9XJwe<QMrk54*-2LxKsL*d;PWGl8K&+h0;*mX?@pNQzGvMe@+j68rp#tB-8@gcEu<LDY?4n=29pG{ur#;kYV_YEN{lT`=Zj3}v0{u_h`fRq5^ucX6Nv6WI?ai20Lg_9uR}D``yFpzSOHFCq<YiT8Gsj1HN?ai|BW9}oe+QiGj2SUfQjoc?"
    "6Jl^w3x);4NZ~%|hb!sjv^dc5Z>_!gyGkoKGZ|UPv*qSO?1T-vsHKP-yjeO|txRl+dbyzcp9ZT3?DUB-(S7jLkjA*t#(SKpP>h=sZxd(Djf+wpfZ`HF7H!6(Og$kqHXp>>#$3D#^-0xI3=DSTi+42~g&=+hPnyi^y!sYhSlNSKjP+v8C?$P_2I>~WGK7TlaA5-;dp=%G"
    "@_8RWy#-%&#8@%ZDp7pEtKx(OGWg!z>h>==p$L%?8BIM<pBD#`8>OHm?XYY?INQ<}+Tihq&jjVN+&|rdcY3>SI+uo=+IJo*&=6>^2%O?W!3Q>>JRN=ZI=Jr30^My$a$L37@H6TOO$~2XUqJ=D=JqHi4p6ay4_=%caRW&10cm^5<rm!cl;+ro{z%1l8x2x3RyMxc;N@85"
    "pJT7LjIM`D>`^I{ppOzL@KkHY-?*WZ*<r+o9H|vAXR+THaqT3kTGhCr5CoABS=2#H%<E+C$TNMtcTHBP6v+hrA9(px`)&M6_$fn(ICS?OcQexZ7F@@^)=Q(jz0)uus6KMYZN?7JimrNjNAv_JeXffs#v<^7@XW3v_M@6F1}*O=;XQOVO2Lu2dsQ;}E{Lz473F$kG=PTn"
    "UT$|j?hD-7gF)jI54|vSwwfjItgYdrZx<n>US`#@I@TavOYd5&Nti0evSGd2@n5nNJr5PlnZSgg$?q*LR0yZ}y!onA(53M8(h#NNJ$9nUrytk{xaGdU*ry)fG|5&;iq19~t#P#{OZJVCbmcfBmpAr2anaRHf*`5uk1Mf2;Gx&=2S{anNLsN$cO++ad||zVo`kO~B>dpx"
    "wHuG0p-2{=<l^tBa?Uk!Hc^r`_OZ7r*S9Kun%uO5`>_FLHLBXTcxCKk*xHF6@})Do_JmYyUXYj3z8m=ky#2HpqxpulJxW>^PD6Bg>OQuv_V6P<NwGm%{4;y_=z_0Luw^>5!u1T$_3it^+!8MN!oG}Qv%L9IaBhS0zH1uP#CzDMVWxyj%WDwgFDfIr_jVhoClU#F*bwdR"
    "XIQwcE~QSu;~OK5_GU!erz#H-S4X*tmx-PrGEtsR#<PA_pnSc*uhH$txbw9f5Tr(3^e5NB1KW7-1$30Vpsw-^@)KOk=({%0yFo*;5q#2)Ad!R%6#NW+KI#~B73YeqSuX;GR_T4EXc>rm+oPjsmp*Mh_DJ(PQeaxd$cQ}z+;=U#c$vqG-q}}qtl?xKZgXhsg^H+(yA1@C"
    "s-t<J`C-gG6>8UCQtQVgD9v1GPq%oDjip-mFP}7a>FG7J<?Yzw<8~Qao!DWTHr>p==Rllr5YliGF3@__S}<HOdk5f5q9(b>jrob5xxJ58=runaZ_2~V>`=Oq95z5;-@XOvItqmVX7>obfKsK_PQJ?=vCaqb%wEGg^CPb_Og%eQfR7mjWb2TK=>iaIfmlx7g^+sS-%Wg#"
    "qFYg1i0f!f6*fZg+Y}J?B*8ao#q7|aQO2f@bugq<m82{3R_jUNpgbtZys)E=P4O{$D|5bQRmKlwa6zai+M!N|aA7p1OOuS4ioy+Kme|6L;NPB+7tFcA%OKRH2rEiZPD8lzjpgPRyn39s1Xhe~>Rdu>7=ZQja4^9sxeFs>Y)tA@heNxqvQpofd-nt~?~0Z0STpjsLQ=ND"
    "pc+NflaSj?=q7|1g`yEpT^zJVB0q6Z7c8$+D--R2x{Hm`a9W=!>S%Yn`9!5A1R$ptC7e>22NTbW&ZY3!Pg?M(Hd%00YWL?BIFP(Y=+Lix*V>+*1>1AFt|vtlZcnYD!2+Ci<Z;RmUmqwJvl-5M5ZMNdc*|jY8&_#&p4yLVq6{x3Tu%jHf$|LuN6&8mL3hl1-TK}{XK8MG"
    "jtxD2-tbIrLSEmyI4R#BbbT7+(9BElOoP$O7_;KRgTpoS$AnS}NGmmM8tKbK8e+IT%<(bHU`;D-vVi>k?t2z4v8`!>gs73MFtG69Zq)I?nZgxbnSP7=YkyOAK^)O9ODsGK2al<LNHHUu>Bh3wM9q`)4`uQ~P&n(d@PTH0V1;Xt4j?IW7VmFR&zgHHPGj^G>ldeJaAnUY"
    "GpcJtvAEde=98KpQ?b&{!;J}I5$8FrG`}i_179o$xmd5aq@IsUk704+1}cnCK7vVz&Bpha#yeJv9OIMCYO*z3fY}{2TO8z=KJk5H&x0B4OwHw54_*@+9fNsf-c=`jwbadth;B?&=tw$lkb&4HFAaGJn}azemL<-tGr)(z6XYg486Fkfcrf=|L>Sc=qF5}40lQl8qmq(&"
    "T{dSry6$3QPTZr@KP}bCvsV4+92H?DI<`9FYhNv)-s+#jPc_L-U3Z)uu7r-v0pP<rQF+K$1(CfFWvA2+dOwqZ2mT+te*NNqGbq1VZ^)k)iM-ybP3K_GIsI(WKL)wDPt~L<QO38p?$+X~A4c}MiKZ1{b<?tSD%_2CSI0*<ExbhUbTKl<-XuC!t*ea6V=KA~u*Q5$qUmmQ"
    "W`ZHywnPSVH#X@F3aPWSW$VqyMFc!+DwRXM?$9%93y4az8iEL&a$hfK!+FMGG$!wFv%L+ic3fW3%}Zg+BEw;K$ukeLw!B0lH2~q*o|Ie$U*c9B<%;jSWaGO$Uy&2(IH8CjJUhFLds-D;5_PP9r`99TzdskC(U)e5Li$1t<R2H1x2X0g$IvPeoJniPx*X)_f?ZbivJ<!x"
    "HJChU^;!(?UDJU2zM}g`W4RXNGHCo9XujAW{T}ZGEc)(kQ<U4WzWZM5r8Ol(-QC#v;Qph*+Cks7K!|%^R&E*0hd5)j9>*Ios0bXMMQRKv%0y_oj5XwJz%X0vO~H)zr9%C@>5C1nnwMnyWxlw~6Jy@xgD#c`YP{0Ou+r)jO3>KKndvc=)Za}FCx&;?I5EAFA2eIk@J23l"
    "Y<4g2I{N-v^=~Tc?SjCm0k7O?zowX3D)Xo8f0!|dqp!9(!cjjxa6$W67BWGC^Ew#wh{O2rcA&nU6p8!IaGb3!4JG9b?5H2eS_OQUP|>R$;uluT=A)s=aSTY;AZtZ^lTxEDkax23XjtA~KB(Z`S9s9Sjucr9>>6;>LiQcsd>KQ1Y0oYogvOa>QS;0YwU|vSym0{bn^D2i"
    "<Cfig?`I9<%sSL~#{-$1ZueJ%r2HMw_pA>utzUb~&T2?+)*I8NT@Dv294Leokk>&*4gH)PQ33<Q#%qpD|7*{+p~H#XK%odQIFk%E_)U|h+Wj13TzvOWRjpzzWe;zjEm8S7aL?i!Or%1}-k-@U9>TuH`5R{~2lPV2iuT5^^j?u&2d^0&HSAc;D~<Z38f<JfU5<;4Dz4~b"
    "cEw^qF8AkAGcg;!r+T?7?{r14#w>@B+{we<fj>}CX`t5J%y|1?$4tp(6TI;9iHUdEg!@uk;=dL-Q^DQb*4)YsIeJ=9$r>(%nG+F++(_M|Fndi=nkywej#X5?>YYOPWY)$#4&Rr_8m>h1wdeOV)-&c=FF5wnr=vc~$KeIok0y_^=65lvqzBFgVSH6@0@thu*Jf>qICMj+"
    "b<I_F$Zer@V3wQY1oJJuLeTLW7Q?Z8dCr>KU|Mp_4*j383qFRvGYE~2Y|(0_xDl7TUC$3!rBQq2DBkd>VR%2OAZ@%1Ux&1_J5@uj<MiFTOgpU4dUcV~L-r6|q~e~7I{lGRV`&J37iu^JavF`#*GK9>S?dvqgcHMvJCO;nTM#<juU91uj*`r>g0;zPprfxF4L(&J8GI#<"
    "I<xNs%*%7Fl{mzAz^Drdo+go^Z+qQ3PLo#aVLQB%2pIjp4-9V}mde5qaZX59JS%<(BL#?`k1d;aTD2}Gy_K!~aMSZAK@JEU&3D+M-<)DDzmchXH}xMnC?l!tsJjGw>jQQLZdy0!S3*?~MM6h@U=m$c{%RGo?<-`wUoPw=ly=B5y<_#U3^Aralh<jbTT@%=PQpTq+K#+$"
    "hL=*XD^N@us0$oDdFPS2jiBvqjCeriG}qv1SfbhlS8iSQc(KvUL(H9fOR?`9R3P<I9)+E2NZeiMuKaj0Ld<U^r`yM|z;u{jYKD(~Ig<69l=OGia2#-%=T(AZ?OY)DYPs1l5dl8)j;`$ic0rF%nK|)R$h;Iw4_sLU?})56`C8{wr2vWTwvOJ2rySM;&G=fzdX-lG$erAG"
    "zH+h6;fxu%cPh}^gb)}RZa~7$kb$C#G3V#RGFfa`(DsCZ$E=5+Rf+P-i}kfz&#T%Uhuy3Q!Pc&=7eFnBAagt=&}SkgTsmh%Yz;;1bn-NQbfiJ*8sh2%g>`y_iCv$U=9q#GW4U7Wq%W_$&}}I%fiHuprkc#*NPAD`?UpGzJJR25L-(afe9MfS1WS=A8`$#^;!oap@aWHr"
    "jhwm4O1dXCtxd5QP}RQu;m7XEVhTE6QuMaLa)l<1S6sDtQS5L_I)4Wt<Qox1S%f1os0`z>Ceuzk15!8&ywNZ<+dZM)U!&68hYx~$DC3z21`k6<R$-Tl4_8uVayhZh?+37%O{4Z0EjvNHKZsqV4Q>4e7&qq82;BG@PFDsP-`y6Yor>NJmdVEPu(B5i?c=v`y4xVI{A{C*"
    ";af}Ujqwv+*im}1-?+-1i(O?to;rfY>UWCis24+`wax%nsV**UEUX%uxEa>f?VYxQOlZbbKUOnd$|YIfqi<v`rWcMEE;JN(IKKtF>=}j9Q+F-omXqsZt1S>F>(h<!5ebp%aGlp1G(1nz;n?*^Tb=n6+ePrvLj`Xv+lt@GyJZwRB5&?;HMQJ<<{O^(lF)3P7eIyO(GKZB"
    "eUuV7e|nbf2GO9nvML94>jv(yeCe9}snG9FT9ZyL#^H~hetHNnO*G_eY7U_HTM=Ry#`5^Sh2WsMWrj!DE~CUBPoG#jTxoI}kn3~6N)y{LkqJK8)nJvM6W**M&`Nj02<jQWx8c0eKWrDyL@gJYrP|OX=#@eldW#{znrLG}1QW5`4NOWTVnXd}tR?`^u=sKGZ1bbHwGw-6"
    "L!1MhwjqHQg>{uNdzV2$R2$)gi`>L>yjX?pEl`dHjJW4QNsAWYWR7TX&v<uWL#1oTUUypd`GpgA!t?_UH<=DPTb1Us3)Ep1lN{jKR?*=`Yr(T3bYi=@#KkFx$E-$GXmEMM?}Xcd&xpiBQIAI;w40jXHXTahN4w_OR?eSY%i4QAxl=|E=clFYasqJ1Zr6RpQ}Q)vLG9;Z"
    "$Fq6S>z^Q7<84cK9UT<yJ%!>M-LR{$pLQ3*9EDgc*SYrFSE=fJi&{i{BJ-W|vB(%TrY_&a0p6|#?eUU+NRN-T_k1nYPwG<}l4*`?dPElSE@WpReYD&HT0y%QY!DRVEFlUAGzoya9Y@~rY?od2w${d7Elz<6YSi-kiex5d1wsvwL|5cl)?f|rnL$I&ri3~2A=f?L2s!s#"
    "E@Tmf>G{FPzWqlP_LwPiX~RnnmNLFp7v`Rq3VOi82G@XGN3I_dPHZ&^kQ6A&?wog~c88#b&F+^$R~M=CPR;$D>&WM$AEFXdJ6a{s^WRT+Yf<*7cr)#3x9!%@j~hpht7uR)@#B@72QgtO;ejV@M!~qUf!=$ggLpZ?e=%5q?is>xpjbhH6g%iM&5n}j!&S*mi0*}lovyyY"
    "e$6gxv1BnbzIF1tTbNrLAtF+Eccd-2G?BLwiG^|{;6FoWzVB>#dxzU@jZYB{4Le8UP}~x=!vu&7Yv}MXw!JS$9Z6(+wU8@259IJKu{Aq|3ib=0@WHg`qu7;m;K3IY_wlTLc~-eFgTPZ^--gL&MJaP?-We_gS{wK;$>+V6_+7^Z=}bnj7~~SUdu<$X)*A1~MedD?<lWuC"
    "_o4jZ?e^kC%TBpr0k6=C`~*OkN<{<Q)b=R}50f>a=4ta7_Tsnob>j8e^T;i~Mehdo=((BhhdStt;9|n#!ix>Z3$cgi?~GrE2bgfZ)j8N`+s4~m;4vCD@)5~avPMJw8eW0qqu#<$?82b*y^ynINY8n%YmN?Zr=Cxvch_BogEp>4J5Vz>IHBGWKCz#1vFh6-E5Ews(yU|l"
    "WKtJI1%5S_r@UU>CJDywbf#=ONZ&i;3$Xb+DCYgszHgEy7sNx#ak<HUb2nO0{2jf{r#?<F#cm(f+U###V~dd?de`DB@SnWyGjjdDzO+^(=-IWjXk_4k>8l&_20Xq}Cv2&bgHf2zq2zx8$>*cFG^jU`-12JvL2aaOHT=vue`0!{*ca{kwcb*S9f%rQ94|MwMqb5MVK1r&"
    "Y1-trJFEiNEr$m<8;mhgJmLhS@{|+74cCqnP;@*a?)Q*xeA|R$denKNx;V(z3*^R&!(Cr!f!7AiMBkx;!p;^==~rFIo%T&ig3oJDcR1N4HrQiCuk!R-@>|MP=gdA}QN83U%&B`}By9EFUiZYAj7Fj-QMBA_fh_w9xI327xc0oml;&mea7*={Z+u>!$u+lPd-OF-i>KCW"
    "Z_eFni;bsIcaJ}e{SB?H1q<G!NQQp&X~w!2-0_mXs)G+MlfHPrZ^sBUdt@9?RD0H?KE;yzY+`BfEeWj6&$r^>oIDmPHL2Q&;w#+b$C-IO<0z(VK8y$4icu`3+ZRq_2q$D^NM8rvdcE=F?Y_5p*d^w@m%wj|LYT6gSnzGhOmw#z`E`N_1p4ReF1IK!)r`-S=)K()D=&6x"
    "qrenGUd`t5#b(LtfS}ri``wQh-tzBHM72gk-%NDceY$9mt3?)UM+Lc!D6w`q_kuUO<vHla&9)Wr8HkWg((F%IbP>?Zp3T=dvzpj$9M_X_AL$()mtJzN7M5&p?O^x5pBK!{biA2yI?yoj8pY!i!R&UU&^FLG@>oTYFjen5`zpdOi;<n$1j2Ad?v^*H27Kr`*h;{lzArq$"
    "?m1RaHsFTfBR@aSIO5-KU9f&W^w`87NE9<1^c_&UK+i}hZ4i4@aOXWx+j{3%r%j~}l^*V_8Au!#P&BTL+Gw5mseL<f$jkQu{Pvj(u{2veS+o|$flzueEI*BN1N`gSF*(xnh3Moy1N>ijX7ns_2D$Ay7jSo3`zC(<!vLS>nAJC!gPp1?pwOgKKa$b`d?l{r=-5Q;XAIho"
    "iXKR>WYb#-xX!rVqne@Rcj&%X%UT^|QQBm&5Mqsn4@JJIEVZEKPn8wlN{IKOXT`KsnecBP3prS^%OpV<u4lnUw{IHjKp83-4vTdB9t;(5d=ZOwoG)$1MfZ=kQ;jFI!2*RDtx8dIZ*niz=_8{tavb=>c=N#awo4E}7+CGFIex2(#!zaw;5;E)J{h&UiNiZinrFTD&uk6M"
    "yE>8qv<P?Lhe!o9QVC5Z0ZT)q3`$UxEecY!E}BXcRFo7n6d^!T(6my86jH4NMHD3{6sS-XDM}O|L==ogAka`y(iGAZGg1_YQWVojP&6Y*B_&a<1tynBQVm-Hq+&&&pkmgPrJyT7>4~K&+f_8BRFM-yLQ<5_&_oRiDAg2FwL?h|6-rVRl@UPGNKh0ZK$H|vq(V?pMO85="
    "5)BO$jR8W^6f_YFNK-*n5j9LjBT7(|1t3#R2~89fQ%g-MP!u!;2*i;ALK+<<2o#YmP!v+qwCaNrGzADyw3O16D@#f=1tCo<N>QUi(omE%F)alJ4MY=BO+^(A6;vTbGyxMxRVzb9Qw2!Ul!-_bEg(=(n`CJz8lecO0wkphVn~FkniZi6L869<sG^moCYXYdsEVeVX=o-y"
    "p=cTsng)d;C|XSerHLsD0+1?@plKQ@DJU99fl5NCN)?C*f{F%~iV3Npp{hhEB3c@xN<pKr|5j)B|9SoI{eRmyVgIoJ2tto1_tRKs{h)t$dw>87%NDb|o)_ai-3U0K0SH@w0I&Xjv>95M-y7-1-{0#0zuW#F`xn3bkpnwO5An)wf8P8GU7x$PEd&3Ir}b^${hu%RAMb@f"
    ")@U>gWy7>MFkk+d#Ka<mHigilY+_`_g31`!18iBdgFqaDfHT5clw}116Z{5}4uK^k%^_s|{1^^@Tfop7E{=#Q3P`wtGQu56+kwN1au5+WDuk@$P8_#uSRf&PnKTRjbc!2Ib=?1_2#yr8|2hPK6S&I^Xn6mo3M)8tuR%}r8WUoOvl51?@MS3h{!2khRL%dd{`y=kaAQ)y"
    "&83u>O-GdoU;H9)?h>n|>LC*uBvpUU1rjPh`0He*nh+5MAp%m;27m3CJREB~f-*|j|Gy%w%D_uSPHj<=*f}O}L=1ugj<XF=<`8tSqYPZ8fVrVx2z27KxLxaU$R$#dNvzQrCZSXzRB+{JGUXtkvP9WaqM<>N6b#@g{%b+41qQgnSSE5zyXaSzPN9?=VOfhzkuY{vmsN{F"
    ")qJbctX}8&QO%?L=O6B|AEipLH0V$-@{SmPs-55X46CVwyI=6X40yk}`0xY>T(ke0-|X*ee>c*5K9KrDkgP=!5=9ho-~fGiUVz;qbnq4Fb}_hykb+P+++H0ZntFmwsR53qfN-68f8_Oef1NI(nW`?Rf;;1qrGmQzR@Swu&I+{aMi?E0UlHOKf}I`wf7yW*i`%~8Rc_76"
    "3mT5<7K&l2Gi;Ss2oeX8|91+j(Z)|C<vcgcoZVGF=n9ZaH*fjF@An=RypU8r5b5ue7#Ke<w<uUN+K{PgvFc4btriDEVL|~Bo$0M?i5_syCK~$myV|jqgF)e2XLVgoj4}*&Xez?*$WQ5@ew0stKkNUfKCJ#_3;cD(SMUxJMO*v880IeI)VFLCWxB#yOfVz;IrM+a%Ax44"
    "36gasCi2qlWNIWm_b95?MK$g$@Z`9XU<!<2(aVvIArQjc>{m+bG1mk%mQfzf7-2>MlI}iCmj@)VQHvk14wu29Ty0d)U|kIw<I!I|`#UYZdIQI#(C4unQ!I}5r6^=c3AshLtqCg)D<8h~j!qmI%$0FxW+(a(Ps!%4f|kFFl>Xm@NN`J^X8`G6>(KIfKkaq??4pA`)GBfB"
    "XEreJf1;@N`roh@u`Ydr$3_)690<cjM*w6nbuSaHKx}kN&PdP{0fjU+SFz*{i$wIBW?M0a3zI|_m`uni*$*998fioQ%VwTVLi*C|LTT7mR_Acban$p<O{|$&m6x}LG2~#Wg;AJp?X}XJH4JdlrGcK8nM;<72~$3c(5c_cp#ne)9T{z|U>q>Ds^g^lJ*wGS3-2Jd<VLy2"
    "WZ>aJMi;OX#~dm!+_@M-uuETlb;9b#P?tPx9&Z0{pI_bz_S_;mx1z;$Jrx%<24hY(z7BX7UH_ZY>Vfr$KCOgKF9MRI)*Nv4pt=q(91PqED=jj~Fd&XqdLUP$s-~rwh6-d_iiU!iC7_d{F%bmJY)tc*<LMC#X<7!yMMHxjm79tt<<v>$itwP-RjX4hFmw<Xz5@HHh7^+`"
    "91M!J<y1%u%2>^q(I`x{C{TqoGG!T+EglByNF$ztlWfUIuGr@a^gZU9QBh;lT2ZJOv}r34ijGrc3Dv{;5H|;|3m9#IYF1R7rVNnz`eF&1JL+9~6@G##AE^G#>#y(rI9JdfKv=gdi{orChL}={&GMnBgd-vz00a`vt|BU;XB=W?w<%0iR;7Yp(h2hi$ZPCT2=sn%9FP0?"
    "*KU5#&++$%%p>Up^**dn@i1VNAr1#2X%J~>K<WR=F7LO?(5IR}^gCx2Y;@y!3$&NSVilijSug_zkbIeU?-1+G1GJJo><kzwW{w)GE`Uf)5ZJ&rXz5|Lkz~?cTf$vP8e9gmX(}fVgDx<Z#;7!LV!?{+19lz6(St<+i$;!2Su_)@0w8Enc>Eco0|BEJmK_iu=3ygX!<|q<"
    "2SNizg)CXTMrWZ(HsDP84~uN^delPr|J^^E>9l<Zwgx`8Ztx%yR6kdL<w5-L0{VdU&k#8wzJ9o!Jx5z8mTH3_pny+6=$EKD3TX*Rpg`6ZJ%`NP)oET;1Tu9y__~F-Sz3;KXN`L-b=mZ+W&OKuIu|t1{js4!mksgurHW115Ft~}v%^^bSc2#?|GD>uqWa&4w&CMp2zwn}"
    "M|?I}3e5dkh8-lCnc#|2&3^m(t<b9)EpSr2{c2w*X7ToxG*%AUmntqgBPMH|Q8f`yEewk6(d=~Bk=NJuP`3{bhi3mPE^DF>fpfSqB#@Ax6XuZQ0DpCr{_LlcSGg4JkUn`2xREG*=~KcIHVOlxc{I}Zk_S`52aqm+plM%|-@=@M@K8YsVh1mg-HAycUpr;ptnANO>=4pG"
    "!8E~%W&(c30bk4zC}XGOgU=7Uh+|v`fKBn|n0XF$Y{$2V5`E1j=rM{tG{s5_)j>>RQ>6kl0WO^_QmV{QiG|w3<xH6%ZJ`9wLSI70c3SZ=$kC)5-z^$!eUY?)qNRd63aGQOz>H-?zIKI3dUq62HfI_HhVV+!*1XA&_CzG&7C@zu2;*ttPD$CaTB5!&!Tq;GVHvbQ_&f~P"
    "N`pY*P|IV1YGh(WG8%<-ETJh$K<H&D8^x!Re-fMy{85`2^GOLL<e{?pL3XhHjppVUhgFK5FO&N&95FB~TIV{*vKQh)>R~Ju7<J@wl!`QTv_RHu*T!}qVf`OZ=cQ!rI-y<OuI_Q~p1-~zW}mE?Gu-+U*q+A)?M+lfLKFf5=~GCk@ZrP*^{F62BrGV%qx1clh8v`Hb0!KD"
    "?i}k+v}t~?0_8_<e_g1fCKxZ|cwwFfSQb#h8YFk=hF1=-&;tgRO$9TBUlzBfqwckyW5k<M9GPUWsckL@i7L`p>(bRIdWPS`0;r0VkHyzqA7Bo#2CsxHMJEsH%+x)8{J1H2qQ<3%_Dy1|0`=8gVP8RZK*0M7`^M8F?#|!|!4$%n3SY2-d#)k4C-TFyk$$k^7F9K+rg6}R"
    "6en6qFZ3K69(6J=xvFx6=EX78W+rE>ZjNqs204BF=R1CDfPY2#5cw4#`A{h!2?`2_C#GaY6vc$jk|ZVy2#Ez2NQRi2M8hE&%7K^!B6tG4EJ_m&l%Zk)(WPA=(vBrn!6p#!f1|(b_c|Isi}!hY=<`*8zc8_B!YcTy*s}MPCA16qc@+!7iNQaFg$H#KUkgx3=@EeoqJfH+"
    "jq^WBSTk&BO2PCN^;m$BM1lv^aFT`0AFgQ7#P!TCIHahJtwlQXp_4y+3sV#6hsgNm<jr*j@qpvchWS*#KB9x_fH=MwdR|Co7Ud~$!92;G-5rKY<nL$8D8{94jd5E+)p}O_Sk3*ly~45<KxG%Oti`dy55%-JUHv)Na@-^{SnDm+Y&9#K_cDTQ162;Fl*%x>nJU!aW?{9!"
    "F3TAhA`8ZuUc0s2pD~IkHHn6xcEkrPI;DMi$K?>|9rvKOKNb6bD*VEf532wsM;a)gYJ?byA!($FT2*BRoVf%M)DaNSq`{S{S19_|j=>cNBsmCvccZA2h)`uojfhyAFVt&6laZ&YYI&^*A+Y?KgXh(S>sZ8NW68p4$dvbE?V2g5Mw8V{aVW&?*Aiml!>@sw;~gUknRaPU"
    "tMFLR9@u<mnj3iLT*p}N7{U{1GB|RJ)`dvOgb{Dk8rfZyk2wVlUZNSn=xNBDjkkJH{+u%G!oXO_h}fn)En5U^UI{n*mPow=GyPn(tzoQiHdS-9jI4h5y$(BTUc9*iSrJSTp9NY*s<_Zm#m&z}ZQHI&t|)z3YWjQ6a4o*W2i!d9-+x(Zh>D_%-|fy9yvW;6RC~b!6U(pc"
    "GS<Q8N1z|BAtmZ*A{uCrI3YnKCWwVHph5%1)5;)`(K3_~1YD4tiyU}@mNrKp#wKYjBq4?}MHE6Br1B_8(eny~vCAx_T3`=+{zLt$RJ$n`4yg40SYd)yO889}wQ9$@3Jkra9{u8_K_ZAU98pk=;yg3DyiW(io#!DtsFvi*ZTR<uUFXutP({Igtb@GZ#X|UnrkKL3q-a!{"
    "4ufcy16V;xJ+8D&g8U)^%Be)24c1Z~nu-|J{1_4w1VuU4lawOKs7Yrf&YMDZS+Twjo*4WXg*fjyvXqIu=P9(NnPmx%?rYH(v@?O^<BWGW#&w40jLTyImHhikTCsSBM1DjS_{CXM0y3ZK@u6w0u(hmCb97U|6X3kh^RDPZ5PxT*)9v$l&tQ+yDF@I5hp`#p6&Qs!B7%xc"
    "CV`BRiJ}uAR*C|mW-<g&(h<T^2oHPd?`H4cFA+n1RIK!jo=hNb*HK)gbamLF6p~tbRm9Q=iV-l@Z>p0j&jDTvxD!z2oW>ckeFs(*Zp0ZWiaVdyD26eo{aFUA86Dr3Zz*{Tn7$qx%L&w+L~05<TI7|L<z_tXHgSaG%)LPc8cM+9*CIXSgbAHJ+wWY=u)|9AJ5cAX3`iXz"
    "Tg9EN)o^3$m4zq`f@6L!>48Djf;miIWj#$<Fk{GNbJSZ<wJ6k$m~gER9AM;&GgvUfC^m%+2&zCx(=8BTz|fgXrYxkfiD;uvUorE!&&L!C)nBM1AY^L(qX+NronYDs@I?*qfs$cZAWe+UAPew1rDp2G2a_>sOd%CvZWNK!fQ}eRc!WZxeUwCOvyE=J=3~UE1o*)KlBB72"
    "*`s><7pLE+!iTn^&4<{iFN-Jk!Nj~{P4Vnmw`q2tCt9Bl{^NxZRB+$Me160}uccfs)J`ZDJZy1HIxCQkiKIY~Dfif0GcI$D0*#He#kP^-V)-yA#mc-fqhg$3<HkBMITDBtgCc~>NrNB67tCG5=&8r-%i$*_q<XRXZ^m-@aP<g1r1uH#g4i^to2<N-&_PT^oODWfke{A?"
    "$?YEg&zK1B822Zr36^$h;gkbubMC-&JsFERHKR1Dtb-eFd;`Otevc=CseGP%a#yAhi9&~{7;?(X{wh+eD26JdfI+84LV^`CnAS)n6Vaa+&5m;}de3GP<h!~yo$(k>`3~mV5v&+bONk&|7-FeKxYBH6M$HPWM}(?9LLm?W_e1YKJ_qpV6Hj1`5#@}63i;%RtQ?M{@Q)?a"
    "bqBfI4c}`MlT|S3oLb|Bf<!AiIxv?&V#=ftn#Iekz!<dAn~Mzi_C@v3u*_d|*%-BVRMic=lV~Ct(LAIM2`<PW8Zo&XnmEx^+K8ToQXc+i(eB{n)EM4FfrGwY=y);aYdyw{@lnmK0i+p&NW~_Rgl93NK+-J0G1A1TCKOr&6ii*i3XD!7M;gGcnrmVOVTE!un7mMEvn<Q*"
    "MEVp(BiVYIXiCwQPgN&+SjwtEL`GhU?+OoJZWQaAmZ|+mo;~_c*4bLW&T&qfycI8%v%h}MX+P0pYia00Kpw&s_Ueo(VT_9iw3UD;28uv1229C8hEX(Ah%IA<(?*9QI=?{{)?}8$jGk#R{d`=f7hq<KtM%Kg%DW|Wy4VM_m^WzzX|Wk_F<9@01L0cU#nleWw;}JoS}Gjv"
    "cSeJP9F?WYG=)Zm24Z2BG51F0O_YL6X_l~%a$CBUU_)$eF}SbCV_M+0cE&ihNIwjyvnVq|ROq;|CeckH1(n92&p1HrJG8izhH)6-ke;r{l-S#1XuJo-%QI<3E)b{r)U7Cudm{rRj!bz1Ukq)5**F<s1QW*I12kg90tEF1Ni^<qSeG&#v<wu*qaJ2;Gb(7#9YiI$wpw&m"
    "F@jrz8nhVJ5ti_aG_-Wx93@SW-3CO<$au=n?+R^-W;eA-VaTppnwvF?sjy&TS0r}+aY>KJ{UE0al`fvrJ}y~+%h-i3hA=~t85W#q5oUGTwY6}5{NcLxepIG;9)MnSkL5rGr6V}@*iJ!=I58DV0O=`80wh*|M><fZ=2M3_K)g7TCMIYyoDxXcMgW!|i9o2m*M;S1=!F3C"
    "<0ZBOzK~5#dHMgdGfgxD61D4|oRcW_VMWz2W*K|}OqAeBGY;@=r6ny#X@>y=tdbCGZrWM;nMSb)RNURBkyV(&)!#iz`IN@R4=oldtDwf^JHrm%NpS@pN$kt&?>)!Nb+qC@q={)m2yLX5*c~_GUNYXpV5xYntcz?(wKJCrKdcJ^R;Cogj$@Om(1B1INecIla-gEU=O}@U"
    ";sf=0Q<fmXyf)>2hHbmib#vy3xn8uv6K^SM!0+xyL+plZc>ksG!`Xj-l%V7cqsH-ePVkN~%9LI{7+UycOPTLG3WPECy$tIWEL4OQV5tYVlc|z7at?+|Ea67S3M+D{ZR)SpUN)t0Xw+?X(8S)W5w3;_AjzO8&=!20vXt>n4n5cVKkRYv(w`rC@m|NOwy)rSAMO1AtLlEA"
    "sudbRG%KR|^$3(}L?xj^5R1X#xRgo&ypaQtN(O|97=V{MoV%RT^6t)D*Fehop%EBSm|Q!Lfzb$A^E}$q#?h-wMr_gRbokT7O!h7IQ5Ka@D5$|Zy)OlapuvqHHY0a3l#(=X{HZj_@oz}Ip%`)?+Xytsh0y8F+<VxpPGya=Ix@M?2TufS*Q=wWr09<hSSnH;2K1n8Hg0Pw"
    "sjD-qq7Jisl|q8E1DsN9qCEWZlyppIw?a1O>d%|)F-GSjx9_J`?hG1Rk0zTj;lr>vGpUD#pC*vl5XB7xVBhWD{Hq<x$8UNmSYMs3<MJfsn5JSNhzK83lPY@JrX?v7D5{B3MB@l>qD3;$7dT)vID&;Miv<bB;U@$!3M5E?sCcs5MdtDxZ&p7EcKcH((6);~>7a$|V3WcZ"
    ";xg?c4=h7$9M|xQACyzJD8G6^B_q60&a?@SQ`%v(Sb`1~6=}l=R4mCa9|@Yabi6RQF7T*ZoJ7P?5d-)}Juyn7rOG9=p`;l;kf1{n-YTKrSjA&v^j&Uw!p}G?MsgTlwp5Uv&n?X9Q@-WgDVW@p8Q|Iu+uib{mkP>;+_hA}ameR|POBGTkWMKR@SV;;Aem{rF`(}-P2s~H"
    "O`-E;2~r@tIt3tdPDc(mYcM$(RHkvjQn}KSa)h85))CR9Z4|w=ut3TtQN*KKQE=X>eDIReQFdITgNueS&$^!DR;YZTQj`n(KC*po_6xs#dp!Kd;@9xqJlfdm?YCXzVq-^?Fc1@v7nbY%gGk~Zbjcne8vGjE=a`4d_xrbd+TGs4`hKMhL_`uuO%*i1R{+LHQvSm)6Oz3S"
    "0S}+c;1A@G^bL#`1A+TWR2WMkfOB;_)QLjlRR?1$Msl8m7$O<2G_wmVW9=!NhDu>U448&7+z*0Nj69QslN{zK4+1Ipm^^ON(Fbe9o1;Gw;2Fij<o1E&5f8*sX-8_2rYT5Oi588e1S`>GWK>YlDzF-2S8?2hqco&kW{U+ukh02acL$V*1^-Jb6gf9kiv_9>jc7o*;hk@C"
    "isjMLH4a`RLAIz+28=G4*bw0>>`Bb62@EVirq2t~^~^=3EA!6iN`N{l#ZxblSqg$08xP5<v+sxkgWh%|qtuczPd2K=fsG31BRIg4h^lECJz7fbAsMua11mEoPdAGecZ;e*N?I`)39w)`D?7+%b1Lz>q3}7^mmPS?$xMp@$oUNU`SE*?cW#zAXqC}ICn0^(5X78>#sY>5"
    "5rR@ZLr7r}deTiM3$VK=|4N@9(FY2vjU%C~nhWI`u&~d#7*cB^hX*N*9?nLDtT2J34`|4k0^s24g@xcX?g)+!?I5d!#KwW*Mti&`NkfJ*%w?cQ86~Url@NoSAyjZIo@wt&l4&G8VN&oB)mx6GW?`HlhkU0pc;Rk-?R|Llzjy8W0o2JK;e=Js^om`}oT-(c-%nSl^@ped"
    "5$hD8fO1O~G=q>~avDaG>Qg)e!{Z!d410`#NkPsAMj4hA10^EyEt%*Hgn-k6!+~X;n!)*|xzQO)2V^~Up!B^yCLmE@v&#jTryOcvoY(+RF($wRDxi+(5<L)It0^KdW#$Y>&T~cRs~F~GDstGz68RNNx#!?tZhEd-tbRmZV|l_Sfbf;M1$-@;`Z!SI;4?o6FcMCGC-Cjt"
    "(t2TH0tzq7QUwR)npcO+y&H(3#&ST?6b*==?dE;c@tlcTxrmSJ1hC~p&^tN??LuHk!SZCv^0mYtOr9`5T%U)tsYBqj)%@N)=PrzREkZwLx~pWIk0R3D-DJGM*vJ#%Rq>$>aIPI14+S9V<d*k&*Xz$?wkyWua51`ILnR@@Uay_&U#CsLl7fOHY9XVP!ak{JbVi%wV12wp"
    "q7{N`3tExb2C$XmG8fE<U?T<w6qghWND7Gu5yurJPGg55kY0r$0FelVB31JqLHT@7DEa*Tgl@+DjeR2WI@jIZ<Lxzf)@M{G{IiQc48a-sY`Uwyv)@>n=&0jWg#^BSO99bacNAb@1}1P{GkYwH{TM5_*T`e>Ld7ZaJ3UB8WA&sjlVd)9xKtN>`XWO_^1_;axa<5<+TKBz"
    "%Hs5R&y$8r7ge5J(fI&ARB?elH>ZGA6p;`_K~&H!OqB&PK_oQNL=>?V5>Z5gbdJCj8ssE#X`v(xhzjxux*>^NDE~i=6u>LO1VN5E18I>cU<3s=Y{UkT%cK%bTW*ge^b0zc(;^6vsu*EC1HdbzVInH!i({^`v`Zm{r9<iXpAfYRXoN5#bq4UADIC$9{F>VOR$)u%7*dDW"
    "YamOZT-?~&+iSmhym#CA|7r326WKIJw9V~#a3lyIcyoyE8V83AsR}Tm#sI`a@A>1%d_?1uJdRaG)5P%p*1%^kPB_yHVuPdmC`B?>j41@*h55}T;;@BIsg*u{vP`$C)`S?cbo#V3^0#pgz>R8_LR@=*6jfGd>2V1|Qt-svUS{XlQwS1*A(T-8Q6B`>0Ki}}YB5cwq2+ie"
    "X!CN}_V=kcF||{oG9*DsL@Wlwfc`1jBko`}2q++d`*To3>1}M-2LZPQ6fu&Vv6mwu%Kd7qO!0-Ca(TK>vnZ0Uu!t5-u>5{&-R6V&<?OUS+6b$x5~e=)U%}M!p0s1=0-}lvf~Qo9B0ob4pQ!;U6Obs2k`Mxc4NS2uA(TpJqCuthc%P5s_4$7O-frIBkJ0+8e6pXgv=#eT"
    "&V_0nc0BKCh1$2wtU|{kKP<SW67^Wz;+B}#V*|G!FYow!^atJe(5*udAJHz};oCmuJvZBrlKmp-rhQL&49ggGPBiMv5_R0jLZgi9I6Ac$=uFZU6uS2N|Exj!^XDp~f7waO<+~mIM|~sa^q(-Y69+8H)*&g`mmugG0+BvuRYcHAJYt}V6M}2^FT2=&vFqKp;k9q|D9=p~"
    "<T(5$<H4-GT32csf_A);s9U1tF1k-g8dP|0V6ZXac|dDe#6r-3@%_3;*|HfKE<7g<4|V5AqyWcIx9~{2rPAVZf(%Gld9;FooH;Yj^>&DPdm!If!y+k2-dIHnp;Tw&e@?|V7(6-_iSNm}&u90SOZ_t)79%qCKC#D4^y`&C`7_kR_-hszG@T&Hi@4F`e-u&U9yffauj~E%"
    "@A>^gf}+Q-AfG^!5K9t-LB!+-1S3Wiljy8GIN^H76ip(~J>Ez^Oc_~=@O~}2KPYl4RK`8-asd(Uk<jq>%g?EvRfHvvrZRq-<s*m=mL9uRNQT0p3ldd|KvJ{U5k^_SyuDSP7)7E0Sw=;wV(DdcFh(;585{|sVA@XOxig9GkW^x=^SMjZlGHxAnP66@W;&ADm(@_2tXYzn"
    "(_?$(C>F)xD#QmIyYdtt7(Fwi6<C)W^O6j<B)ss*>MEtGG-APO80&^rNgAJv@Go!M2UTFNWPHZ1{EY$J?|dVS6HgF?fER@V5)T)Q5d$Pbi1HAm0F)zBJowCSl%JO<iH5^&Qoc@%x*kwK+8EH^H%d|@k*s72Fv<!FRa#Qi){+w8@nVs%X@de{(n%;#J@`2@tv$z+k5kuU"
    "xOnm|79g(-ZDQs&$Z3x6&U24gg40KQ?njfVB2z5@VKA5(!2s^+GC|@wWaPyO1F-}59C71!$--JI88?&2{rox(VOFexS@qk5g)qOa%R3BgYRpp5!a@Mmiz$sqW(}4Zi~vJxzRql!;6W{z#38oKL6S)UsGJY!z|xc$(uJ&7;Z-z(8$Ouv>CmalBIx#vyF$l9^Y)*IvQNrr"
    "Nf5h?;_T*}<cmPg$O^Jm1}R^)*O$VO2tr;q1m3g^;F0x(AxjbzKClT@aUzdgIuzpcbyV{)xz|L-mD@X^MZgZ=D5$X&06qut{9+q=8Vz-Gvs`6v&PUxD{m)D(n?E1l=we}huE>l^EMRhbqT?nVDy?XuPlG;~QYH;>D$Eo*%DZ2E*OZuLQF(C%q#<#Fv?x?!fs&?+X{_)c"
    "!fwE|x@;-<ATj(C7)3mT(7{t$J^=Z9@$$u{dN7f-`r*9`SCK=(>yV!^_LB-}&LK&7jDB~aYfRcXei?i$>G{WqNqJG^NMH;hB*q~zj37Y~K?F>op1BDUQ;|djRRKZsrj(!z0B#6r4xtlNDFOnqR3W5vE=0rt&?PFg0V<>_!^Mtd2Y_-`B8Z9!CJ81E00S$}W18YZJFZF4"
    "N(sctO482g%}UCE1pqRj$vi#0UCS#h_Np}&K(+9TO3)A?Y6e^@`r4XlT@Dq!xiOp3nn6L}RmMnJ##wHvyp=WZZ<d_4B%Pp!GYQRFraK&ao$P+Onk<cKZ=&V=eEO%MU+LKjmDLB1fMcl|mcaUwLr1Zr7@2KBR&+>H*J42Y-cRvy{9aqu`r?R*h^8cIDu`B?m@2B06c1Vx"
    "LXXa%WRh`!+OnabDFBH~aEWpWfgnhPAZ#Uh)B!+Zu12W!erMIDz;E}2bGI9(dGpPRsi}m6H|d-(YvKWnV}w+&s)pn-VOGY~2p5(K38`U3h3PD<RQ}W0g(_eanD14Kz8)45y+;T!O}0JX)|f1<D%piDs@{rjP|ACl*HPdV^kSn%x$SKG+MCOOGp_TiF?m|k`o<1w-O&Nj"
    "33{qfmjixInaYt->Qi1KEmqTY5@!<8dPP`M_9q4%b5$+y4w3#$J8uAB`WUFvDKHYlXXVB>dS&yFK_9&5il@q<>JL@w^&!xwP(4U+Vw+iG$E7F<VB37*90q9qEUFPNkG6$fDx%4T$5tLE#UPvj=V|_qkA~qfAGl?9q>QWqmYo_?57G<}48*)8{82%y5R>7+nKSE&UQ+R!"
    "3U0(h4I-=*vE#gv-XU^aV6ebAjKAqj-2K^~!NL`OIfj{`6#kqhUcleO5_W>JJ}e=o9#7MuuP}ZLc*GL@M4}T-MRG9`e0;&ei$TAJa7<m{*PoBc(v738eqWCV^ys$B4-L5FfIOaWNFjOvXlv5OCJ;YJ5TGtLiN!@oaX$~i;0ML!_GXH2z7VJ*uD1%ny(~atG>jORaowX2"
    "d>?xsk|^748nA@e&k=Q3A_@$Rbtb+Gb!u_7!K%RqQhM4-S_R;Z>4kLf+kWIP=bolL8B)M1j7ZIbfq)teM*Tmg7;d;-Q^k=ob}StA^i(7<#{z|lR+++wxy}wM&0!*jvSA`JKKB<Ffp*?_<G_Z5#CH*l2ntkZ^Lt*DR;hCo)<vl~Jb6}5q2Cn<I5cW!x_r3v_Z=LI#Eyfx"
    "=V~lHb1xaCNog(Uq|l0cpsvfJ0|<b9F<dgbQ}-~Pb;?m26%Ge5%f_?r<HY5Tu%THGgz8;Tp4d7h;K^-QS%x~ozgZRz?7=iT<Paf75U}qG*BL>P)NOtm_GDp+X04b<ux7;wC=6*l#4++P>t!;1tn?27iLT>X@B9-}leES#LWjuAf^WgIT!XO$MRU)&GbDbkiMo$RhWPtx"
    "h9;BueSf|^?=iSR=aA6(q%{!`6gApYV+o_z+j8r3j+6W-{wREByYS#aAIIU~bJOg7ue3vGk|q?C2^(#ufUjk858S{=7~1l}R$pI}zbnQT3!$)Y#LSsCD#v1!0+T7k%Tl5oc<+rlmKE8YW8$TOWJ2yWBCw4SU)r$1^t89gi~+}Mev%HGkV8ol40K%he4jtr(c5=!5l5rk"
    "@mIsH<A&xrXJe5i2LcV6IOB&b(2sPUPlI<okeZq9RSw+lj?HF!tf7MPT9$~yO`V4w$7L;Bs`6T=dV4EOH`696@s1@i>jVf`)VgI`NHwupN0HjaD-1egsLxzMKpt`v9-`+R2VIcpIl72$o|Z_;f#MqN(vnnXIgzqaj1Cvz@)@dh6^jlIj@y>E4s`D^r~2Ut?)M;yt}sRp"
    "JIt?3iWdF7SAUi3Y`RazhquQG{DAX~iJp;wHld3i-WpC2OuS#@IVwaT{72E}_fL1{I<yW<7o~b39eA8qCKrC=XqQ6+FLzjG7NKx{!3E`m=$)_OP~V|o{M7(6?%4SJdY3=0_2e71j){&T{}?E7dvZrl!W;*Ijq-(aZj|5(Q5l`E?&xiVbOu?-D~9aTc{qSRD`dH3TJ+(l"
    "Zlov@Z9$j=X@mqc+pw{ZAYt%{zT3sXV-U5auz>yB;9%Oy{K3u%lMqL#a&&YU<;8@h;+i9*0dopOq6^Y^pTEQ6JpTFm2>5JtOI7}4?lxmX#p)e0we8U=)zXKWy-Tw3Y7>BW6p%GK&43Y}L5;RKL9O;vCnz{6&s9ZYztXpbdu9(`!l3*$;90KgtbfFiqalV6WJguR0rI~J"
    "@Gq^oVzFGzgOQ*@MGcoq)9Y`?h<FbS5WISR66w<?pLc2nH?%RZSTp1HMK1`!<iwj11}v{2V1Wzqt$qI=hnx@qdRTx!dVMV(q^m;H)EJZ*4!Y@4%g4jG{vK~BJJjJ~RGj8&c+QidcqlP*iZ6%s#@U{ibFXt%a)UdzH>qQ^C4(BRXiKuTh6<D`E0a{D1*3s_92(57C87()"
    "dUDk(=arqxf?62)h|rrFzDOR-pItoE)!5S`Oiiqm+OjqSVXS?NqLuc}FVlZ9?(O$?{DJux7zvM;De2*qA4vivAq21lQ3{_saansi#GPi00-ocW?=P=O20bi(zf<g{6~;5yvjk`MwWGd+dX-rj>+ZcYxbe#jHvKe%Am5;qjy)8mhTS(J{U2m*kLkY&p^`Zq%+X7GY_Zp#"
    "SHrFW0v9Xa2A*69vAiF~mv2sF&3SbX?vt0=cW+c2k)~un!;t(kV*K&ZDX*eWkNGj$>yPgHIzLCweF{@Z`!H!jlB3ud1Vp$2m<}Ky#DyR>B{HEP5hS*t0UnuYa7DT>HK*m?ui<CO$Vy25sj4;kHHgp3hf#$t;FM=F9Z;z4o6P)<<X#I?C@kz)fwZx@gBHXFu%Q<<j_>vI"
    "9lBo(4ClE1<R5ja`Mp|t!9b@4)Xi_FCx$Hc4!E&~CQx&t;N+nsSjJ<6t2!Fl+2EPC^uaIO3M0kj%6kW|0y~eN5yIJ_?Tsr*H{$AJk1X@a+4e;{C`Lk_m7R8brX6pCF9dWE32Vj(rs%;?qX&IuEra;Qr6x=yX%@MMEVwH)RxloCWh!WMv9fsTqb!J%9A8ANs#GL_3}8~E"
    "C*HQyZoQ{OhHVr+2ezsHBo<<$UiVOTDpq^`53~5JVfz1NzJ7dk`!+qkq=B&}Fk(XzUcmsG$JZF3K@KPo@&JTcC`llRmJ95`f<bvLEL0^dQ3Fs@G^79|l#>MsNR<&qEdo-fuef{vW&C{eM_%#fda{-YvSF@=W4qjhC12AM1WoF7z!O0f?nI3ss|xz8qFL*tq-#=Xg-E^Z"
    "y5gv0nPZh2r@B-&QV2XIm=wY)NrRCLqf9ixQ5oLTOW_4f*`w|c7mpx~Bs0Z|kRk5P3c`J|>5pZ<hPLItAJP2aAdk0q{HggF2$Cb^NckCpnuxgq;L;&UOn^(tRirTyQ6<Ag76=$*P?Qjc3`wTc)3DD8$3mac)4atM^!Q^6i3mEZy>ejIRONaS(P$=6zHMs4f?)qL1n(|1"
    "AI&TAlchR`&)%Kf=sb$^9PCMj5dI^h6P6l3nacXj6+&R6MED!^|EhAqSwe=*h*WA&^StFn3cYY=KtLoVQOmYv{FRp3C1X>P`!pDNwm%#AZGwG95J*EUFs33JllX&b!mTD`ZJv3A?F$B?PvPI(|Bpi}@vkq15ETyM5fN!nL)53tDjuL1k`E#T(rysM1XowKP7VV>O{bKZ"
    "l{?d`5y$17i{xe12V|m(xPwEq5ZC3ksCud^P2>u7XZ4#KP_Rk{wS+@P0QZ<4Zq89!#3U(!g<J>c+Z<j)I3H$Y;@1j1a#}@0q3Vy&Xi>Zg7il9{`?9t#ekw37w;~26V+91NKKDl((i%t*o2ezIrQn*N`l1e*ywdRo8B&f>Np3|ZWjoikvo2Xuf*Pkru4ux}&6UH$#nP)A"
    "M56%;_3isBfMjpLHZn7~(18lf*FOx{eV4m7V7y3G3nVm&fGT3SQ#N*UbLTNCV;xR?%_!ldl4BT-Cka87d$i?Z+S<KTu31E^;ELK!dMzmOjqcO*kdNc;Af;eEEc==Huqwuw18EFn8a}i9=`_j9!`2}I^%8&&@~Q+MV+7C`AXx(`qErf@fPrW!Q~;)?kB`gr_u|-+^6#9l"
    "Hmo|Np~$fUoEsnB{OuG>po0d3KRpTS@lY|PL&erd;Yc~Ojtf`<jBRR}QPUVf4e&C!@fOr6WVUMUQ(Q~XBAA#`Au+ayWH^L0AA{8XAq5gI7-VzGfnR9=YUuTA7IB(kOgrW4k-dg8tBi3aP?M_CNJ|Q5oS5G{Dc&fQC40atF)3n7E<x<$8qy3I*fhEhFnYgKJHm2){a)JE"
    "Gq<((=b8AO`{Eu?B4S^QN13C|B_#x?P}%|z1I+$3+}=Efa39#}(&u<NU-6O}KX$KWi;q3L{s(;T28I!%ZKfdT`w^n01h4LbL9q|*X1(f8&W$;bG8yO*e)uUQB}Y97dSO7%n`gd#>|83-RBu87-xW$#^%e~gGz56y&mLFi0eN&%Nl7i?P)yjXS$%6ZY;YEQL{r1sS01rp"
    "%g>R&9;+PsY`vzM$*i4P`!?fqCMahkt~ht#v>9e^ij7N}jGhsC8A`80#f<E(JaXOQsc6flHC2k8T7^N4MGEbJB$8b3RNdbF`L81D-gr8Fffs$=iKlwC$og0&k!i#3b3&zNBGWoRS=rV4ejnKD*MG1<eX38jM9QI*NlwSOey}~$&F<yj@Bp}2IYH20;WQn1X*vt+*$9Rg"
    "XaRn>2^6T!ncQ)NQHty$Vm}{b<n4$sfbIeWEfxfoGUtJ~s#dPtDQg)J(2K<c)Qx227g5G+xsbAQ>Sf=p232Ivb1H=y3PL$Ke-^9MLa9x&`B3l3dK}lFP!uTAK?7Xvrd4P~t3fMMl3`mGg<YV#LuSu0<wa{s)1fW3rhN`}GX_@&p-r_syy%N3+r|mZa3b;0IN0OwW~r<U"
    "t^>w$f>D1BMHa{p9EcmpqCyn1JrHM&1JY+jp=QCYjO8o_qKgR(<YT1G%NtNuI!8$eVs%@XV`9cOUFR#QLa8@Tp$R6Z?TudSS@tHe#}ei<g}0)LWlDH3^o=jyljNT)bVY-sj-E%qxAEgdwJ}RE5fdI3UgF;-jF^dovCdrD{2#maC#%#at^Ek5QArmoK2FHAf#Kz2Fk>H*"
    "02Ji`LrNacrU(M9d1B$wfaeF?tlz>;CH0<m>XcN$)ISo2Y&0>1WLl+h>y#Hf!Z0%=!6X}$nFEC6q^#Af5va>CO7lEzvXP0WWnxLa3fk5sz~wZcYxuDPPNP<r`A*mx!>~mYKM@F$1b+ec*&tCu0<CMrd`cpNVUYW>vz!NvTBHbB6+?8dLbAQBTXC@hXrM8s#&?c!$@E9%"
    "H(7K70VRswyR?*yY;0q8+T|YAwHrCaQnjTKPCrzHfdRLO7=K?vJwH!TaUeh{BektYn@3l*$J+Sb1Mu%&o(Fb6+el9X&<OO2dO<<zLI83?$hjQ|@d=;?C~Arzs$e0AiAtfWN{ML$5<@`%6t8RaDeiNDbUydts-J8S@iOF;Rn!WhzV?0Nw%xYhBFIT0Vpyyh<hxO3%2iOY"
    "lzX(XOvA<aNplF(XjCxIm>@#GgwCtL)%chbe*|X10vCqe_*e!NMibv|hYTX5ZG?DuE(+T^y((gi4s^={ObnM@cx#cdwzY@KA9I(Jhc37z;T;;VK!pLB%cSmPj*fWWEPB~15;(qA;}VKKqsKV%ecq4eK2#I|^q_uO0f?oDMVk>+M8i-_pirWt`-4U&G*M}giHRtQfC2>-"
    "gdziBc_1nrB50zBfWn5y@aw?yWJ2OJB#*=MC*)Sf>-#*OTAty;OErSFlI=XGY%Q!3>`^uV=J_Lt0YoF9r$`wn7m$!rgNl%WI5=Za7=tow2Qr+#Y9EL5l?AB#xPvm>;m~^T1%BU0-`ls{^uE>~q&CEnHGNJD0z7nr)}|I>LQI7*CYGXzX(j;$7lgbdL;&Pe3Qa)7n;M3-"
    "_}N_S2+ca`aPQDWx(~4+K1rjcl74XqO6h?t4(xO=Mng^QqJ*Kj?2%gfNULF+c2HWhk}F6dh%Up_9AgH7jK7pnj$Cj=h&N4KbIpnYLxaB_9J9osXMc=QJ2Vx0@rm`ov}UJ&!ClMi5OGMuiMGU}qoO+dEh#or7()97lH|+&5Q|<lYX|L4`eI1lg_k_2g)G;g(zL@8WiAOO"
    "Vl(d=#qnXA*oXtk2o4zmL<=d8cJ03%dj*nBNY_W~)5~=2gd{MyP0EpiEI>RKc|C1x`s=MNd6CehlYH($=S}-hm(DBV{%7o>h^VPxCX#`G0tOTqLPQhuLKIA`P$M!^4FXJ%u3xs~aTKE<Y-ywl8Kb(_KDu>(Bv5hGt;&I4c?+x;vMAAyTCAS_q@b;1ON2>gEYD2qo+XQw"
    "?S%y5yH$XzSX*-?wh|8JI|@%2@@VAE9nE!!){~JHljilNQbCUy&War%h75YFvyy_wC}zA-^XF_ZuBbJfxJLCf@aK1k;`zE9yS68qy1P~|w6<Vl!^@A0w@z1_mNSt2e3lihnbm3)>Sr6$+?f?R2hh2^9~Pbdx{PO+;pp`>PdI(Go8AH;!u2xaFItm_QQx6X@3tpD2ZnT`"
    "&gC5<Tr&P)2_A7Vph>iv4`VqXJ+Y|<;S@?3kpK)K3Mcdsqc76vF#9vF*P^E*@r)SVzjUglH%h)_27Yy)kJj5DL-PJd4jLTesPiCMAE*qY>@3kinB|2X+IS3sjl+EUtAXsitF2)1<F>X&*79dkTdOg*8NjnaQY^8iX01~!6|O}v-7I9J3^-Vf2CnKm1qhnlpr}L$*kwJO"
    "iNO>LT2z^sX+t#Ec9@cB?HbvuUm^-v!DU!9bbxSvjN$Gg!Jq39vY;aaghs>Gx8ho!9g&5!8p9tWnX7|N1$qX}B~FKm`{jk=;j1AsS&w(2o?{{oZ;<_w9qut_(@!h?k19g)F&<~-N12TWAi)n9SD`tRaO4*N)WRrDiE6K++H*AEMQ8W-L2AKyj^RA$Wj`Ft<oX6K>7k&h"
    "N|YqZXkieMo5(P%u6qWwD4tZrpt5qsmNl>{qP|K-mG8(=46x&KdC|j<HLn$b*T_=7#Atoj$oS#(>$}0(=0895FXa3QZ}>%d$I>g{nMarD3h`<Bjy>MXeHX-un5Po{F9;qMlL>&(7*ESAtkk&>44<p9<%h`d=LiiA;O{$L5aKHYHAM*t8(;)d{Lb2RI=E%un<x^`s<LO*"
    "AJUPKnNlK7zl!ausqNr#rZvzI(J8R-ozr?GRsbQ4Vlhx4DS=!lj1B}LBY@jCVWSG%h~5a%#WX}(BlB56rN0f$Xll`uzfE_h?!8sqG~;h8;L{k-t>-p#XFf25)~*8;U)Izcz-Mk4PAVa^-FArxc(P0wLec~owJ!!3Gt9$xU~1sjpJ$s4YR_v%vs*do3jU>G(&ea9{~8pd"
    "ZL`>R{@*VTp$};x58PrG>83)FG%h6K9MJI84uA+i;)@1=D58?Tfv&o0%J`4jIZBl`BG<1U<~}Z^=&bOn01{_Z!9B8J)toAyGUgYe?z1LhTH;zRx|b@<$yf}<V}TvKcvl-Bx$wEpcQZKh+t98>igFhw(4Hq9xk8>lt`ZgFbMy`jttv&WG@|1WbGDQ>WVk^R3@9()#suyV"
    "{q*>x<HaS7<bK!tV16bw+2yWgn!Ykn{CBd!GNpMnoSG52%DgOD@9m0@ep;5PnV*GF<2%sEuVcKo%VpGO3n8qzXpA|eaLmOz5bQNR2tmP$g<<hEy!R<xJS)5UKVR4Qf78Z<dW0ydR+U+5RiX$6q6Ug$D2gVcpoxe&KJMQyhhFDL$jZ7(gw)4+kv_7qL9mT}G^LPz;b=uN"
    "A$;vKry>hCH=98+UoJ|=%W&@l>^%g1B!R!Y)6wFht5DF{c7Is(Nl}?ZIz;}Il~%sEzoWQ!j{8DQ4G3T~ApkKqVx}-xPQ9PoUK-;j1}rNq`KSU5HYoTw;1)BXEgwXo7xR`Y<=EV76RK<8i;Z8ZO3{QqPr*t^V&xpLdXP~=Vd7O0a)*d&h~Z+Ur(_g(J71W}G*KCrzZ&A~"
    "h9L+|jBMC@OR<IpF|<^p&{RbzJ$M-z(!$Kn3FDp_(Hhz{w5dCnr83&bKD;nN_23>x2Ez}DM+O|v6Tp;MxokYQIZgUt8ADtYwyqZ-<jusZQgY0M8FHyL<e{`dauN285-i~zjT5SlM39Zyu;zJ27*rt|Vx>#a+P5`mu5d(e4~oXBj0pGjXmt2s_I_|rr*p_$t79do8z6(b"
    "NM1^Za$$^y8P*QzC*cGU^Z5Aq{vYHJ`Mp#lWOB-p5H_rcSdd~ErA$B=XUDOWM;Z9DEg?b%xwDe)^D*OlF@gBArTS=F!%u`-sHX|@-nD&kf_`U(QiC%{B(azTsKoAe&@ZS!Ws985XjBR$aU$Z#r#PoJaHlQ;EpiO8<$CmZhORAb+Q%W-5EaL65q(cus<yXL!j>rGnHVV*"
    "YZ<uOmQ+t7_)$oQ#HS<#N<P+~7+J39mky%5HdYfEV09=ij4=F#?KPMhFg7rzOi;_QPdq*foSh$(WFFWhiNDJi;=VrabJP7`qWqH}k`oLPfhWr_$wEy;&Q)TTkb)E`DQYAo0n$(a(jh_=trQ>*kU>2tPY4jI5mSXBNC6PEg)IXgx!|UH2<I9i6)XYJVisfs$2x+_C~%OW"
    "p(J2s<P=zWQYtA-MHrel&l3*rg-!f=@xy_YP8@Nsnn?w2(l$XfLp4o^T3(~Nk?UhQ#>1Asohn?o0RO3z7O?dFO3{8A<gY^@M6k7M#ltNcMBRotD`JlHl|Z?lo^-uq9kizFKhZPdaON0soPT;{Rje51w67+pm3qz?mB&o`;rhZx2Ub0~<oC?}Psh6~{A9GQl0wX@I;$Vp"
    "!r;`jbA8#uebHQL@A+#F)<tIh<LY^n=Ya}QR)s!;+GUtPa|Iwo2N?i8q`DH6;HUsY*5Tc*{1>2LacH8c2BQsGwiLA;ZG{yI)>&Sw(GWme918S&ZTL+wUu+~%wu3+2L5P-m<3!LNzg&fL0^<>kq0yx~;bawDJs2)O+kL^>{sD$J(OWpEa2&AUY-+~FR!=Q)b;A{bNm!MG"
    "w=vj&$D1T<YxqZhd)V%9b)&v(qGoX<w(Ub5A=F`GMF3YAP&iomDM?;daG$qW@tDABT-G(9a2hMoTwjqcxZf;Db8o|yvf{m~v)chOG6{2LP?k#w0hD5Gbuc9`?JvJ_e>VHLpV8sz_>Xn%>V9<u8bv5o36K&e=Mn%ubA^F4flVY7Qjoxg2q+iWaV21kR>Ev;L}OO1Y0Q)f"
    "Q3(Y|*F;{x5amh`i_nOSCVF~~03@9Q1`v58)FPAxAee%H9V!yYFJwB*K*W?n7!8B5{TcZ!*~`qS($G`&>VjzO&_s?PiIolAqCS*>l7uOmkXDGVKT%@k#cqi$N(is-3kPou6n47)yU;4*SV?7Pjt*@ZSY!uPh@d9M#Lf~CktVa@s?4crxMz)=(^>&0DhRvI)Kzgrr#K0a"
    "yKcpj?>gBxws4e;xaZN`s;OLW2=5MY+iYl6U^A3MPbL@&R6yIwKRY8RthlNOr2Bb5g;plpFk7E&m@un{46Mo1(fXE0jf;XXA+**6Hu){}ozO0eBjCWrqkz`;WjezREP~8d2!NMoFsclP^B^oMHPw_spg|<1c2-0o0w}d8#)>qeNUTL^GRPpV!|UuIKew)mX&-bD{q>HU"
    "esgEl6vB37l`8s2G)^0FG@$)4QdC&2sYO$!W@=?GPj#qmluLLhcc<P65WikO*&ltqs(W9h62S@fWf1}7G$26=TnQ^+a?nH@M1ay$LQ1@Z8cH4%5`u6DT8L0aAfRFzP=X3+pg@6`ArgUF0sArvk`7e`)dWQXFeWkqgr0>2b%G!vGy@wAY=Q8D;?4SeeLYxqGo*KBErX^M"
    "pTF|$u6D=a-O=UX(vWw_IK_Al<#Dz=3uZQVY;2lG$Umv|S#|aP4*R~bg|XPLo4WXq0QyCS!2bK*HY&)RHgTb?C^{I<+JtAViFa$jL<U#maPI1>rRAPHOOkL1n)E2)CmW`N84L!9%9zQ<^^y(-_>7eTBwVJnSnyOyBp3`TqV5xxh$5EIu^1GtojgnQW57XvoZ#0TMV@AM"
    "OlTV&#<gr40vwy!X=yO89O6c`I!yA<a`z)MfYi8vypSR55I+n-zanxed(c6dN5IhIY-}1=69%dkvyiwVI<dKv3Pv(;dopPh91Y0?9XyRvwg*{DJ>aXUv&K1~0O+NijkR78t`I>=nVIR!KB`@$2td(;!dV1!FS${^D$FnnQ9H(Lz+_-+HRi(oG|pMSPYmq1UJOLc+{i)8"
    "C_3QlDsWidX6U&C76VEzjvOi$)uhbxCPgR@E7MapG%{}D1PBoShyY_SK%Dy$RXv;ora=?~+8uMSn#-l<6ySCafRG{Vi!6%-sX#haaViz1b5fKPBviCB%#m%Tg_@HbBWA}~&B8G!Amu=ENyKu1M0lBaWI|YzXjPPO$7Sz{HPU!K!a4b^*+8q~j&9ZI9DNT26{T>sbJNL|"
    "Mmu6!ee>ljdZ2?kp3mHL;cfw)Z0}rZFI4zHeoF4fP)RXtt2|9@oI+$=w5t_jeEx?IKfOX<lT;rTwW}dJ-*We@X4X8DhjG<bxlhya?(TShDfga`^};92kF68dil+%$3KoDU2$V>Wqym&CRv>1mGW6tWMIFaqu!&+5m9|Wfa1c0^2v7|qGE)@;AV|j^j3a?KjJb&99)Gd;"
    "J^my<Yl_{4PB<rj78SiQ#}dbcp=mpBh8fuuFEey>S|{}MT8e`VTgTZ&+f+xg3hw7BQT_ExOpMi>23@Y0W^*EwNioM1l%XoSzUsSKk(oe?`tZpripdGIF?w8u)$_ed((<6+CTm*ExJs-f@EZvh3~E}N&GfZq#%jeO!72M^5^#Y2TN+R`roM1h)hD_3zDNjcr3dQg<A2QM"
    "^pVOI`UaC5K@sb?aNljj0FalSrT9}gZjEYHQ#VkWxTU9FC17PJT%tN56rISfBPyw^{EzL3Kd%J+@e^FQNzp&aiRBP^eGrlXCFUAqb?h<h3<?$j;Ry7Ka5(f?P)E05IC5wj3VK5uiGU2fJBh?9DKO%-GW?Q0<JYgraaeR>W%}~W$J{(wh%%8D3c;E1%sSo>;DNNCR+#^T"
    "9A0~yp8fR)l|CL3a04s{tB{3lq2=LP*tA!L!n9k2{S=4EaV~Mf<}449%ddwFjs8jXQ)_7YPQyGadwZ!eXb}d~-g<G8u8s1`fy}P`x@cdbJv?&ZONU{%_C<_0zWCsIM(g@N0$|_rN$QV-MJWr_GDu7L|AVil9yH4v#bUB+^m~4^gX(^<6(C=)DT8Rr90)^&Kw}tALx>QF"
    "P{JgXavmIUwlgzKVO7W&1A>f#futH{&gTGG`i}s{M>FDKQjj*-l2~AP#)5p5{Z)*tUgs;N7O=<{-e29<O~x2#V+YS8&Qipn>>|qn_h}Tbk*<eK#^DKsw1Q?Bf>_!E4krbIycRp0Z*=uBt^4GeCalAa<1@cfavHl}CiNK<y9iww&{Q^6xWlQ248hv5jY23}r`=<pD*=P%"
    "92z-5mVJI$-QSIgT2eT@FJh$7m^fk-I9e9=x!J)afC`+FV?$8JsjQnd#<VKwp0IBW($G_f3{h5o-_A_nPdvttXdKo20sDyptQG#-pppU5bNk6|@;(O78So6z=g2M0zuKPH{%rTNSD7i6r2lZJ7x@`GL5aq1H)C4dOAaPYk-!=ZFby|Dmai#h3_Q{ZCf|IPHHJ*7oxcYg"
    "r0FGte;wEU<PNhVq$M&Tp4ak*xCPN-89pq+yqWilH*K+c;u|UsFkv&IeW<FBbIP;RA^_0i0Qj?85m=WkmHxURy6-mLy?mM$nU+S2`Bjgf(&E<kceo9DbiczOXK1%m%7gaJ|J6GI>^J{JfoNznJ_SIk1`+}c48Zq<m&GFpNANsr=({ImZWmH#^1U4E4bIUI;T;@M=&ea6"
    "ZPHtf=H+lY+YXxpVql7pr_KSn8eAqdT7gO!26W3%))Rst?BfHZsYSm@om#?QNTzrL8-?9O2}Q`k-J955hBs!D<1R_3AI=1bP4~2kuiir(XrAzR^PpbnL%lwl;lkdlcQ()OIB3jnk>6qu5YN4##2<%~yuwX`_5+m^Vnxd6q)1>H1N+(`ZucL%g^l)6<YuHw&Z=h!ji*qG"
    "7-y9+2kx!LPsYu-IN~DvF)mE^lroQ}aYoMKwo*x8&xTpH`#@QdPGL5gs1HmtzpqfXFE_lc!X1JHNEp>n*+_6&C<I2322iIZHrOK)DtAD7&iT}<GnCVV219Z>#2p*c294ar*&GiT={f+o4j}?9U1@=Z3ou%Cx#TsE6(cy&pps#!_}w{tAV_3-UDKWL_z&PLCNF~+F|gJy"
    "2@Gw?PEU+HU2}gOi`O>IRA3O>-EbI4;9+5d@@ZEZxba2EZ$o9v7!P+=D`4<BM-eMRhNWUL*n?pS#|`4JV1G^8mIg-yhowVp9pz;usiCkg!dM4n##4aq*aE;u!_rMASK+ab>`cq-(Qr4fE+<>%8U|pdh5RDgNrDg%Y#b1&0qf?aTiH8+V-ABfSGCu|o2o9X<bYWknhrUr"
    "Jfcxy(mTNB1_X4$6_>|yB@hxH(|nd!Ur~rmZ5ol8c_Xwh1M$J<Vnbnt%7kC!r?uE*VQB#PV}0|E89=RCliVejbc`58RYb|M=AlYu8kmb#^aPG9`S*A&{27(SU8%&1f`8kGS58dFOh7<pv?|~eF=0Urp2Ulf@Ts<%WCI9WEw8NpujGm@n;AqbC(zqzqO^c@w8lmlD!)4o"
    "8>T?d1<ta>)Pt&m1+Gb-fRJM2d&t5sF40|gqQO;H_nlO<dmX)WpW&5E;K+g({S$<Q45KbN_}!*f@8c1Tu3byxp8(_#2Z9?6vYD7$A&}Z)VzAIrup0>pE}>jOlYwrf1uNl39SRR+V_(_2#NICbhIjsCSXt^=hh4^UWkjdS&i+GGDBKOy{R7#9&>V)waQ*9Y_}WL)huv#l"
    "tenz5%$7}5?M^CM*|sk@=6)S;S$4`jwpXGd8z%%K!PvHj;_qgQEHEA_q>sUMl_?g^R~SeG3IdXV48Vy4-?Ra`#k`Qlrv^r&b{m|@3y8y8gD$BB^)f~wX@n56Vl2?@i+RGVKx^=WI_-J~k%k{pLq2&QYsH>_#~Xam(AWqv6PW~>L6|Z=d1AOJeWo=&&CJkPx7T*D0BG;L"
    "6>UKVFcs7Xk7&*+4Pz0<@tMC@TS*Q#w^HK9%v=-jEbyRIMl{sPZ!wkx6zqmcB-PT}<XP%EG6n-Cfz}W&J{6**3e~>;HJAROkprvqP@v)OdCIdl+uSY4V<*r4x_?b^(PUqDj5!=?0J9J%!fl1cv@+k~F;nEnw(S1QkJNX9<r4jgaHmfho)UkoG4*fP50Pryp5+Cg*iCGD"
    "^Y_EoZg2gQ!{86s5E17k`eSHP#0ESo8`tq_{5Bi6r6Tt0$?{-*)XGdC!YwoU(x*J)F!(&Qm+QDfDnCD!s^_7cbITJn4kY3k5|6_Iv#7yOBLGhOb;bb@c)$og2|-P>a!amgWl+v_*_?R0yW!VRRb~nnc8Uvf5HV)jA;TUW<Ms*;jI8aq)574+88YS)6Z=sW4+oeSI+kq~"
    "8PSu5BGVZ&Fnl37Q^Vs+m&)G&&0B>6*tS*2cWr+m$=<9aT4Zxa1?Y*e%7TsKbmQc!SbH_zHpGu4X;8T9QcInH;|F0n&#Ao~pDM9#px#**g_4vQ$!Il!A3<T@u3s1`V&^njrIB!X^0~veEnb`4;sysk1NBslT9+uuw;l6bcLdUoP0i<Ml91#2?asnN*wJ-5RR8L+a5Wsv"
    "j}yTJFXWz0(dog$4=&7x@l6A?!RJ!0>|so|n))n5WsGsTcfMBHkv8l5>zP56wTx%AYU3p$#A9^-1fb@Q-S&~4jO>_`qDAnbIuj<*kd~ro*bT~nlJ}(-4Y1Z!zIrGrv^4pKh3l<?ti~4J#lxzQ#1tYk1LML3!v1&f=xZG<(aX|YS~pqS3cTNq9aIFzaQIpzYEym1=qF|n"
    "@c0~*;D>rvWV06EYV98e1*+dMs_LM7B&;(|FwtHLL+Fb%YmyYC9iGx*g9k<2q#grgZao-y<<J<|JOrHLwr}<4O{ZpOrrBL01uB>4s>pBpy4yAofc2q#!ct-VMhwFQVL`MSmZu=R=dB2483t+j%cO1yov^?%tB$boD}j$NNDU^-Zos|&7t+v_PsaDZk)DQ|k9PX+Tf)YY"
    "vxLAv5g#9k_;%gXwd-nbCss4*7$<BKBKj1{7FI=_VK!9D8cR2ZW+7zt#k0t=NHUu>1?><IYP8HLkr@^P6ts~{e*(Z_%7!VR@*pI#DKMWl{fSvnU^=d3>v@n6NZNrzxZ}FWta)Qm<Q8$XJS7CsyvSih#(K7nZ@q6Xx@*$=h>{M=lwI0I^E`i_LBHo<_H%%<8|>9UdAyJ!"
    "&L2g!l&$P!4TKY)0bq)wE3uaVlHc=~XbPwqOm*4}%e`PoV4pUEkx9UMt=-n@>9ywc+3-z`0!yD5)Ok{tcUyf$?tuZ6(%IFksdHGn3O)&~;3kO4W|9zODyW<+iNnTb9xLD;nlRvG4EP-60v)Y@OAvDCp{sKNAz^{O*Cxl6?i|WMf{MXdHbnE`2(%4M7|28Cb=_>^bFzdF"
    "+<UGSuG%bfLm9X$i2)!5wu?Tl=Z%!x%QAGI&U53bi7Gv?m&4Y6b*=yDzre*t#pDYKH$o)B9UXgqW@<aVo|)D5;@=p`7O=V$+FnaPVJ^FLA{P)BiSJIifdfd#3>F$sHgzTgAC-!j3h`x1*y+C>yDW8mVc|%Y<*_XS7s3WWcFY9*>tSmveYqi_t!AI5l?UGuYg+G}Yc@R7"
    "<DTQI!^P*5ccySQcsWiq(0O|GjqQe-MTbV-oR$FqK$!vI<RE?LyaSlpIxx8ngnDV@pM+9ztpE?UU)Gm*2ykcG{8LZr_02*d3E0R;8}L|2I1{gVJRW@ab#MzVLC4V87_1AXV)#LsBPWd2D`bt>5~G>djPdQ~JKg(~eyGK%$`Z@6J42?{icMh8jVpmvk59G=C+yQB?jRnz"
    "x5^6<D(a(8qlrXq1R%AU1kHOW6q%gKAP^x-Q{j@Vf`Q0_0kD4(3U<Gjbl>g3GDbmyL)wQ@!3{Bub`T$sOH%=KJla@jAaIg=MygE#A}^IhYf+0j&zi0wO@=z@6!*p#7{+8GAOpLgwchnxv$<w5%#Z^1g#*@ns4e>31rjX_o;2<|+Q(j>Mym};*h>$aa9d3;X}LC+sZ*kd"
    "23pH2w{wpQ0wLlQTQt?G-n9<Fmd2=O1&qk9WkAWqKHia3h#5hiVFgIVEtDQ~e=9AZFEPis_f!y7?mdyU6O3QDJD|aq1n|rFmPL;Z3g2J`pO&%sz(t*sgk-s1t5rZBZO~-$0Ob+}7sHbaI-JG9vb6|6ffXf|F|TsNrob}+*!>N{HXjV4izp<G$bBkfe{jNiBO^7XC+$7)"
    "`?Po1YxbGQPmyLy>pMOA)IS3cCI{SoV9;mzS{khcXW4LwfdFt%c=wCY_ss2r+InJ;VFW-BDXO+iM=H>FLjj<w1Uc*Jk@zwb;l~gdJ&56PoeUpduVom65~z@|strnDz_VB|l!lOhwU0sS*Be-csP7x&s-qQypKw7@8%>`z+1t8!(03oWyFqbjM_r&I(HVC)4u@~u_pb=3"
    "Uk}-KQ`Qv0#2pFlrZgRM#w@AK$PTt9g8otR!X-q_lUE$pGP#pSx;Ca>Mm%}0Ei1&ADq{_-Y*S~r@jBaPp^aDm=!n40!44K#Lw7-ee8=pB0|&@@K-@X)VQZRQIh9i_^%F^b=7T3%R*}>n1{>XRe39YDPu$d4PZbD-p|^e&FoA^vl^_GG3klF*henBBDi_zvqV6djc&WL`"
    "0@m=0hWVG21R>FNaOUlhN%6W`Y=rd*Od_|@QOIFoqzuy|L`FEI3xqZpAurzqmQY{>m=>l$9!G1AiAH8;qW+D;C@~2<oEpaTE{^93#ipB={NE8W8`v}24j8a@3|ul%fJ1qZ1cOQP-(SXd--$oLklZm_Lvp}oD~w>-6k%dmg}lg<!L&Q+gNK9l^Pc}OapU#Za}Td^4W<0%"
    "IHC2S0V7@Y=aNkr2wU!?GIsDw_WJ5-B)2*yBf**TY2@6he~`P7UGjb}Ec$obT|VqFH(oX9h2g~QYx1CwfeCi<=P-QWKBobWq$21xP=jpS?qv96Fzxm95Dz6$hHms>$ky_;z4{7Ry?H^OO@}X_Mm!roa|<*nnio*EmzWZVSrRs}#7}L`oni7<9_V(VC*U)G?4-OengqDG"
    "G#r>HgdtDY2xabL?3r#RB-%(_e-0RRcz#Mwco_QYr$*9nrOzXv!Lzxn400cWlcb^{i_PRLs+p0ffno7J(D+5mp1;D~?fuCM!xnZ{u+;2vRi7bAd>}Ruli-ml5R}0T6WU#CBBRDdnm=KMH7hJ=Ut>TqrO?m4h+hHc;X4t_-lvs>7;4mFQ@4MYOy3VS#8v^efkePE<~_FM"
    "kRWpL_jC_F>z8IN7xKzFalf<&cU|A-nK^gMi3(nA3l@m*oZCk%`z!+<zRJjU9Gd4f`QDgX@#l{E`f-PlESp8uQ2sl4TDq$LJcfM!hu<3nU~5zMUPHFG@N2iAs3Y`ZXlu}3YeX*iU?{;1I5Z(i2Qa`eJ@gr_AkY^Uj0Zab2NEEm5}n{-uJ-b8{d|EC8k86q!^89(YRmU&"
    "7P;`l7k82KwI%Tgd<&q-DiVV&{?MzfS!rl$Bi8}4$-0Ym!NQ=r{pCv&3c6gwpAWQ?WG`T~tnn=cN05Z!uz+V?)DURfLj?`sx%t`&(|ls97YBkg!=WoLkw&qKaOki&j^jrNr-wcr^RQ1?-p#s1ECH;WuJ3W!c64Tr@Q99uCT3)|!rLU-J0mjWyA*$nVF?e5J~rhsPvGKh"
    "6&GqL2nIy`y=T-*8io!ydAl)ygD?!i<3a(MnVF8#3WkO3vVd6ziUZq7Vu6{3&MA236Gdn<Tj7wgb9GqnX-1YTA)(l3cJ7NI^$?87+Zx1b7TxH|*J$IB?vKW@Y1WTILVoKq)G0vhjtM%Fo7AH}lm@}(<clq~CYdL2a77~5XxMj0=hU48lHAKA@H`9P<~$blankU|(*}Nb"
    "!ZE!%y$V_gV0R3KUHtFU*1?IkH!02u?IX+#iFvB`fZff^i?gXM9iFrqt_E$WO!lrXY?o77)-O0By=vGoHI!BHqFsjw;M#+tmCl!+2$iN1eIiK>YVH^c?BG~5#5Q4lUhx2YFjWN&AwU!*0YKACLX<S9&?Nwr1yWH>AXO|$LqIJB5j4<^G$7gr(3m8W8$K323(4Jzi5~xK"
    "ABS(<%iV{&^Zj}K+!_PjcC^U)9WJOdwR(gqgHu~+$&bGB$~v1i5HNa0!?=$G*WfZDdHBJW7T3$V2n>cq&Wxk%WceHOcu47xX=>=UNH1#CH^}}b+`Ba6KN7sT6OboKauASk@Lkp{V8K6OluCAYFUx&%eEir7yY;Iu&1+hPH%4547&#=k88CKsHiQVh%kkkDyTPV_a+wlk"
    "l_UiIuc1dry~`i|tTy;C8=F1#4`D%(iD>i<g12=7RXCSSgM9B)$od>vE-s+K$R_8XFmMCuFPV?V-d4-}qw-M3)a(2j*8R<*PR2s{<YY6tal=2u#(1W8pF_<A!s#S6m8*%iF1W+oW295GA|Zht(_gs)af6Vww*pVZuU=*yJ9{9Yc-;dMJCJ@dQG-?wTO#L3R*AHJrgk)I"
    ";9KrZ8<jOC?Ckys#eLBOJ2ow<)a7M!JmfdkcwtF;K|aA642FG7ef?gj+r@hhA`4dE6`1gP9S4;C^AFCDcu<ud3t~46w{I$4gW<$YnSNHWje5G4;SvD`E~?24L{eqM%i37Ht7ek6{oHG;cV{ogPrqTSf=kvn1X<eCV=G-U7u?>1WG~pe^G9pK&@s45iU;-}UJ$Dt;bvZY"
    "nR}JiX+kRf_QWu;w&E&SK|PP<(RpI$ULU0olL6dBY8PQ6ivhBBc_442%dx>6uk}ccAYd<l8*_y6wFTklU8kyxWV`TXPRk^);l>sto9)7_`%Z_3P2U2ujscDbpw(CjFwD8zWsE1D7D|D5+6lS3&HoSLb1hJi{4fj{I6jyO;0kFwk&cFf2tp8G&=F05F`w1W=?d12=8`X4"
    "As#k_teQM~ayUZo%y$(IvmoxKOXJ<4hT{S;o=LJX%0269$i&Us?6n(3Voeo}b^|w>pl=c)#CMBd%vw2d!p8xhL+XmbmytIe0qu$mZDBs{W!~9mdd<{i&*M2dV*rc?t_wLbL1M!SXkh~dd^RO>A1bmx0874;w7_OY;elzkU=RcefZnWD4*a<oc+xP8d5i?1#0t!;z|wL$"
    "-F{^s7i$%=@qC8$zR!G-$F~APB*Dw>=n)8U3sKIeFGF~*1Vnhq*{-AxjD!aZ?E=Qn*|@8l_LR;3$}3CV{<UHrMUW<L!{LCxq&$&mX|;`Gh9%C%IN=bo2Jvi`(93{jR)O*#Xm#J}5XL4H+nKM}eS?*X=n522ywTVl=-G}<BH}d@0POY?;unsL?C=j8DGA-eKM`UZb*;A2"
    "As#cm1no?Cl^}nKV;TJW{s})zBgZgNmu7%Whl9+dg+de)LX2)G7?G}+;D_6xhQn>7k`Lnm^eMhLw`pR|v4mo0^><$HmhWxlXio`7MM6Rq+(*bmBQTwggFdTfu>wWg+g3DsN)*3>fR)Ff$G!70Wa$=R3j9D>vV<ZC^)q=tk^0|vFHGV;mXNY~)(;0v)Uq5`U+7VG_&KK`"
    "><w0Ly69k(05Vabz=`mZ2~6F(GOVXDXZS@t+$uYu3oJj&Qp8Qcr?_k-f{>|c(ws8F0fumr#o_O@ErI)DbUG9uL*$VNMoaA7pfpgni)>yA8!#|AVTK$>FB?k^`~ygkSxlx~0rRmeVMHj}=Vme$rbJ#*`VNvc96%)yY~A<Qw6I(0+$C4)&!6UW)pII&qj`g;(e<mj%H(&)"
    "476deY{f+?Ymyr%LYkpf2dsvPO&lZIf<xNVoWQ+YYRUU@evRSh(D8#S_{6EnnU7vVCmDw&aM9K3pVl!KH9`|SVu`+%pk_#62}7tHBjVCm;i0FUE&%G(Y376^@FgF%N%1UmnMuV^NZqoF5M31{1`hz~@{nJ#mNt}p8*vFpLCeqfAF8oq9EJfh(Jdo&$c2Yz$An1ZAZ9fP"
    "F%x0fakz1x=rOaiZ!T5NsIqV@r?(hmuOveRLbVh}SU>2Xf%*Fe1B4~{Ko|_iVnEh=S!}}~aO~e+Jd(xFTwW#bWOId0+nh;tVlWsmsCjnMx!l>QL-tcaH^JsGN)sSpFwwJ{Yb_YOWyz)6>!1^X_un-?XSPu@7)F0^k&^9qxAV-W+A@0dUlRh+h)D*EqBJc56uE=wMhHwb"
    "U+O7#LK}dtRB8cVoVcWULi~@J{Zj7yEhkcN$~0h#Hq!Y6@OvQx7oF#1Ern$P<S>$L+<KY0ha-f^j$`utrRc@34+0qbi?=A5tcXIcegh=j2C>ndx=8a|LIZfMx4Am{i}GtIs1Ce4QU;u?RK(JK2v8;Rv<j*fhXg=cixBUw@W_q~UH7_QcZ;4OfK285Q3OULY<^x+aLX_)"
    "T7liM+$XJ?+=pq+sZInU(0i=8Lzi&d6_#Xt&x{_^56vWfJw+D^2X*+jDtY9h)jJ6}%@ghl3|xNJ2xPrPqa~{SF58y|#wI7+F{Lcfp{n#Bo=+8Q&Zlno4J4D;$W{+_H(@N^ZwY?_Am%771+0)lMT|nqjQm(F!&=!EXNnRq_%IEDWixzz=*y*oa2m`81LzV8q8~<H+{QN)"
    "BT_mb2Yn8Ld)nF?Z#R|4ikwYb4k5=`lCR;Nj|>l~Ab<df5k*4fW%&3<!@!o(Kt8PA7e+#RN(m-Fh{(Wvq~thA>L?m4+0?~=%ZHiFo6tyBd{_k8eV;k&*EKIkN0;nE{8$!Y@hcyPt||14I6!*YpW^nEhlMzU6ZK3(bef$3*N`QAlM)zQlZT@V3l)ga;f5B5j1qyW-Ir-H"
    "SZN3zs;o{AliF`tlnP66t;9o&atR&If;|V*+T_^KAkWeKMifMPpPhCy`aiLO?-)tXjbE#XKrpRjXfya33s9}(40Wb0bvRp|%@&8=qg^0wJLe6TxQ+hmx+`wru$ESl17I`E!h<F8EZY8784uJchXc$QbxjXTj_B+xY}8`cmMob~157D}qb>o=jM?W#`x>vl=%mK`IStW&"
    ";QFBl^M;q8kFH<C_}Vgr-RRqV0TDtEezbW8T&If947suw0Hd*rG0W43TLrl&AAb^bAngReG2oDc!)XA}0iA&Ebd1@(Yv<Yjwd#ZNKPtsto7sMN;$qF#Y&W5LFEL}8W9Ok*{gj9nj#&_{sj(I)?6RRIkIpxO$b1&C_I$-zGB*7nVn3rx)LsyKUyN(^f6?60oBMnxrnCC8"
    "=PiZoJ!jOk12Di|AoysTmn_Z?B2S?ei35GfssitZBxM+z<v5&iuy2gEiG-Es`(P#3!EGZB7<g-BbW@8;ZibdpsIVadL9kVA<|;At)~Q73MVi)4PKNQaD3k7tESrN9gWt}5ipzF?NZqjdVQJjb<B@vo->(*YVNC8DG_Vu_00@B<lbT`KXc$JmEy>134Gp%wy`&;Wkl1~G"
    "k;l^|I(>efbr&xS_8P<UY%DoYKG~amj7m+5JYr&6f(e}Y4^1dq%|9+}&omovl(#7qur(fMpBR*t4FS8{wWg+n(eks6Lio#S;0zVPGp-(kWtzwalGV>lu;Wr>`iorb_MV{<9?glBi9=%-YgZVRo_MRcEDx3@O$U>p&(KUl0|4$@Y5i1$lt9Gb$S4>C$}W#NyfP;sg9x$)"
    "Dr8bOrNP64hfWs&xUJHtaIVqY<>@W6xxPbyxOpHHS-8+4gUdy6K>(lDiXp8s8jlef5b0&WlUS9ctA8~?kR+k@p~bXf=1@o!20@hq)h0R=dAm%rTyyxdjYH$R77H&iB?V<o)C2)H7P(^AlvcM}Y@2mMW(S)?9?RP-J`>=*D_4F-g!B1DM|$OHiRk>93TO;`u2h^iIzH<a"
    "JHgy`A47=1_4dZRGkvdjj^6zO8`rBTEC*#lI?qJIfJ-`nMl^5^Aba}RWrsY73h?eUY{<wO;~c_g;8rdp*@lkT#D@$F$1#?B<5hw17l6VbMd}>Ofy8-lscjyfM%=E*DR!!|jV$3onA5K`u3o=Fq1S$qfO_~Qqekm`#<Z#J8&&F2WO~w1jNF+^wy>omYGFFqnE*DV0EuI8"
    "271y}%&@FeB)NmyH}RR(=a$Im2GPt#rdIjbjI`rONVFJu$z)*w7=^gS^XBfTg-{fh0=K$T(?zH^9ryh7%p!)sYsjzy8h|gyqNrnfFmB7v#&naqJX#VHwK6+uvO^Z3Azu|*7T%mFpfLFu0y9XyY6%)9gh>Vmo@)c5OpXVZ8zw3hKKX`&CjE!i>aJEJVTSQt(&pJ_(N`K#"
    "+AmO+NW^A+AVF2mM6?WWEBczuheT`%+HA>TXN0NAmQcyaNC>z!7?=l7u^uf?EJ81lo%E%aPrb=1-KS=akGR3KokT2Dp7_SGBjTyN-G;V9Y!kr&l`V9iv3Zm_hCL*J`D_NYGTa)e3_2Afzm10C0R>_ts42ro!dYpQ!XkO_;GNp%bTP-~(vsK>89vCDd0<+iHqs92IpIK)"
    "g9$g((gyte^`~^u%P*k<L#`13GPEy*27>t^vg#VhsorUl!=i}4IXFpr_e9Jrw}EMyu+HJIb3+3}LuV6IfcqK^r&|MTNPK*tRhi*E6g8pGMMWbTe{67{vvLo@@T|^f#ZqX~dW|!I@%zrIm$*qNtit&Yh7m?|MtRfq@oDlsxn!f_kk8w%KRMU4zz?(<rentPaM1u}K*8^|"
    "VEtgmF=O_y(YW;`!L<kAJC5i<A~?7MtD82%N89r<`tu~u)th-nUR4>5Wc@cI;^?R8II}KsUzrtmh_Mmvyd&7)>+4$`botgR-ee3`{;&izn-OPUWEZdFIMNFa6vjV{3lo%|ud6~1=Wp-DdsAI)b@m7yYQH1d7!4&Qc@<u7xNCzW<G$#uG*5;#+f&k{ymnf>v3@;vTrW<z"
    "M**v};Twp=D;5%lQPb5n!P~Zzk5np&fEMbROKItu)+TK%D*73zOXiDL6*-_8k`y2<m0s0x4Y2!vPXedW+rt{nbUqRh&{x1ukG;_~z`JwZ#NWNyt|mAaAka*?XxO!Yr`-x<7$s;lOc=cZ4~^ssp1=`hGA}p~EEs$lWQ&=g#;nLS3(HX`%X$zRLI7h}$oEXrZF63&Ne$*`"
    "MaWYuk{`nX2_ps!&AJj25)qKBt3-d18!Z-8IX^p}WMe&-W}OyxdKmE~WB#N92r>s&{TTwch43Hoq@u~v*Bpa}wkBFz4D3ch-Z^4qN)p|GI1i(h1<>LLMC5=+t_LhYvn3!Q2v=EqaLSpQZm|7Q%610yEV621Yb-FM&u8Mw7Fm5bKSw3_{`S|PGQ;G`)C6CyIdO|L-w(D5"
    "g9PD`1bu`736J#W?H-<!y@o!{e;+O_G14?OLt{f2!L*pcjS0NQ5XIj9U#r{qcTbB)XW~Iff_yP7KcnLj$Ll6PJ^oT3b1-SQ+X#%y!L1bd;G*w1Z;Auu=1xJX8*N?RuW?>RAei_9aWcitpfq9^LS|}he~IY#J09=p2^Ja-ufy}29TC9D#!7;3t4Wo}h4pK*T8>C|A_dK_"
    "$`_|tqCw#8@5;yTI-|Gosx=>J=>Bn4RU;|1QY9P@Us$w}EXlJWsEmgb1&a{RbhK+52jEWtyMq1uWu`vtkP!^lwiTw2wLE`AL|dO`JBbMfWE&3+s>62D)KX?d0KiBvHW>tMZ81%-OfQGn;)u=8?f%eT79*{??5s=}&k&DmD>^qRa@o_LIQj~3@oS+(M`$2EVi9kUNc4Fy"
    "_@PmpyVNcwz<u?J#&H`81!FCuQ`}hmP*^aM<fQ8zO{DzWM5NmW;)krcQlk;N{ci7h*4qa2ldGkKU3CmVfX#{+*wDvFBN(Ljjkl@g!uVO?Pg6b~AEmJVVo~nu{Ds5T!UQ6Sd>ViNNYX0O)s|@tgc!IDp(IGf*jQ5y3vgy}VZ%EXP#Oj+3k^1^)J!DQpOnQb%w8GrVBw%_"
    "F|U)l*60RNDGbg(88id_t<cEFANBuYl%q5t(1aPFYCl+(<`E8Ky)>AHHvT#iO`>ss;O?(F@bT}p<ugUZC)^{tYY!q0=-qu+nNtW<H*h$NBe1?j`L;81C>$TynA>X>Po^B%Sg^;#><SPayT0jaUe`N{evq@)fm&^9T0l_DjDW(K5J~BRTEk{VP%<C^k7yy9OMq`X6(+t*"
    "N$?Dm`ks+PoB{VbyrkuGU+6*<U~bqj5|Lf6zvdx)NBgf<L`*qbG!Lp^m^v4%DFfvJ0Bk%j!sbiL=f_q=;adS43a}HXlsw*PIRVy?!briXj0pmY5&6Zf`Ov;59!}ttnC!x|8zYWBMQqSP&}F}9T0jhy=d%ne%oz{_ga!sa%W(FN1ce&_%FhCDV9kssalZQvkXR6Eya50}"
    "oWwT0K_P&yVj>mJUA>J0_;euzl)IkEa68dV2rw)JWX2A3=D~6nro@M$QQBkCQzQ53RnPoUvHW6d<M3EJeY;}ACQu$yFk1`>cu|C0CZz*Q)-C1FatP9~14PlvHlW5f7o4FPFVquIh7oi&-It`oF-9E@+0k_&u*UG4!pKYF33tLUf#06px&xrhOe3}`2e8-h;)1naN@+xp"
    "IkxSEvge7q!5$z$g^}zu`)pfcwx<2;3-1+}{<!a7HpLgihbA!t$##zELueRBji-G9gpBfTYXXA8TS9Py2pJ4GV*r9kl(%q&AT9PS-b2P_24isU1WdqDnty%@wh&f5DUcs)owmpj1PZ~nEH$aeT;YyZVVJ|t>lj#IGKLV~87K07U$3^_n_<s$L-Q{T8&Buc0qyMkU1((U"
    "Awonkw}e)rLK$M+P(f0x4A=GZ{rFbcdg?x4DS?<WFlJ;x!ea(8i|=ChFI^-*UV;if;qP5C6dU;+&!4QTrVPLh?1EfJHo%51SE3QO#lpUMJK%pil#2%%Z)quk0sC3=m6)fzE0fZ@Vb`jgrCgRNg>jf*XqC+vt7K2;BDNv4Uu5Tz?6zE4Xup~KA=DFQFa;7t0Kiuz1tmt{"
    "FcI-KRTK&KKzWIOGD#(P8))w;IfUPN%(6);R)JMWneCbs6I*`8Cdt>bWlT2^-ksCE)_;T3?>@j?#@Z)B@Q(7SQ(#9`3+#0;kRE#>HP0``CYIE@1+m(60<dl(l#s{_lG<R2GY9|wX8Y0hx@Nth-{<WCoUw;VwK!b$*=O|5)5flEy1YRZ7~xGJpLg3sG^R;^XE8G2Iy-Dr"
    "fHoXYMQ5AVob4|j7q(meViC_K84pf|D>L>r$3o2HMiEUCccEg~G43GRcH2Ty3<OqX_+PutiXI8PmWSk{j?dVL1|;-^zxo!W?T_a?UhifQc)UK((!PedEwQN98~8}gq{cyHGbnG^u9`AfM|7PITz9REzTj3_JMs;A$G3KmBR$eB<_Hh=7z7DJ9^v~mF~_pCV{hm88kke#"
    "N`to;U(}jv=cuX(5+h<*Fg=?FXskqS8L<cUp2lVO(DGqZ6WL#<;$a}p?WSf7+ujR&I<(57Jl{{@k?SD+2#=jy8+@Yt4LmYlt1jy_;bbr}ciGb)0&Wls$nt<*pY=2oi(E%<LfBx!F#+uJQX5XXO3eIJGsZ2Q{^)2l=L2*ygcdC6B)m`{B%>J^x@Gc4Gp4kD|G8wY{$k8o"
    "9r=B)7~?@hfIJWr5+6vm%T}UNi+Po+;m^|mJjXAn4@1Gt?_Ng-N<$XpLJSR&VKm>^U<88%gCGn826LD|`zc9x*#heu*w+&ozGrsr(HS&t3&QoVmAz2Vh(qanqr)b46&JxM4&kR+#{gBCA!*!X(kap9=T*jdMbjn<cP-T0LXgp6=|{ofKrl-nV-bsC2{eRl*q;U(#Lwl="
    "&Gf7cc`df59?JcL3bMiygAx(~1SkzHk5M}{v(F-a(V3<(wOdV985w88+1};(do_^#M|QsGKm#z#6T(yk7+Jf-wy3Gl9o)d`ARe|G%?nR)nGg%-0C?L2`5-DNVOQ_L9;1TbR+mQe>KGk*+}QNY2PPRVBq>MCs~G@Lm#BqtnN}|1_8>3SE@x(8o$iqpt8$1$<G1qp(O>2N"
    "AJUVN_!|0;F}3f<`Pgj!K>`=VnO_USKO@66p#A%2&z6obX4zd~wkNJU*T&T4IrYb)VyC08O^Vj^Bf;0h);;lyMlVmpZf3gQDR(8x!ffl2;`_8-nLs2K#f}|65<N+MoU*;b6g!*p(VWIhD0GhA@`C{=_((8>$Ti?$gT;{vzMzJdA#h3zH&6mf<M~ld%D5HW({@pw`BML3"
    "NPewEL;(W%2kqDp4%j_94*zmhnE)UN7293<774eGSZ}l*M=P11*j_3anaQ6VZwRPurqN(YH^&!mY{oSQL!ZC(?i%-LDEY`jKih%@S`wvx431+w6;u%DP#F|b7--nefv%mJLhOkG_6G(lVq!=U0h;=73<8>w>eU!=Q8wy{Eq2~fi4BN}<WhwMzO_ihO*9*AS~}sstMUEP"
    "8TWaQ&no)*7G*qqKFVLY7?U+V;e%~7+XmKdAK$?6pXp-$A*>I2Zut_8rEnTZI5(OLM}z@{dPZWxf!n#DxbPBz;3D$Bjql|xRSTAf#a5eU^Wt#gGuuK}_c-_u=VEyiz&;?Ww8YqM{ZpBx4TB!733wE&N#HUuQe@gtOno6|K3A9u2ZQV;g$L)9D!QkEt4k6(Bx<*AFz94D"
    "EQg8Ha*)bG5Euau*n;3(Y^WwY?yM>p6$45W<iyCmNWXMo;ZI;13##zZVWPY56@l<M2gq3u_X&%LKLPQOmvNlT-Y)+gev?E<CQyq<8acs*n6zoGCD{!k3Umn}UU$QC3mzt0Uj?zzghXWMk?1DwIctU*`b=;>9i(X)gU(Jjw~kjLQEG=yA()vJw`NSkMlBD_a;qyss&I#y"
    "-{+)PLHQUh;tcA>$SZj{x}j~*SaLz0x*otB>od^{f;+4S76AYViz{m#`gF{>0g;*AinrDTGK)z?(TurDAht;AUq}V)FpaOhXZl*ZopR@z(`wguhF6&M-B>s_>Q9B`URX(y+V;e;XjdFA>$fe`f4pUQtv7qVUcrcghp#TuggR&-$qEZzg(~2|woJkG7Y0NLFDg>xcGgUQ"
    "?%WschVYnxqeR9GN81<OuC+oXoY*8bsq-a(Hfm-TsY?v((i4iHgoy6{82JgzjKfO@oQKWpzkkVgwqK5+RSe%{r8S2ID)RWfJUEzCW_le@0jOlZRy_HhQH9wVsKzq%uQqBRwlIuLT^LjnA7aJ;Ve{fxrTQ?CsjN-qHgw}X+d`_6u`blcFJ8CV0sKi6;?<^N0|m{oLeycz"
    "Q|-c_b_{a03%Slf{Vq3h)8W&27zi07@@has?`Xm=04&-_39KM=5_@&nlHh?0*9VX4N3dkWgVtl_DMeMs?DcL~$F6XYO%<?(h{{KZO%$<(0LXC<DZnhL6kudtRkXVyTp|cOf0hKbd3^_zi;kz<d~rD%W*7d37AX&IZ=k`8O^UCJD_T@3aA0`_rNLPFm+Ea=mKbn2kT{-$"
    "glPf8V8~r&)zFzwpX)Pac3^=>X|#?pNl?X)O#SP;6e$(h7UGN~PhwmgU5h!aFa&K^i%V6zVUPfL8eI<rfr;%zlL>e4U_{Fe^0mA}Kk*cqOl7&F;~G9z@Y~ynwo;)($TbCJv_=>UX=vRBJ}-j`5{`k>4h)>AO1_6|!v)H1=*SloPT-`13<K;eSoL%^8Rwur1(vj`$O`$&"
    "n<F|CKy4snFtg)*hniRn0|><y#b=3`!~rP)iu&mB=VRI*LR*a{wUI4hgt#eC!v0Fm;OQs4x2iBQ57wwU=DkVUwk<`_WwPkbVyp@)Qu67G>8LwvvwSZb0>{m54U4(OoLhtJ|EgfBf8y=p{%m}oui-1a(%GbD@cQjpJ?CYVv)b205=r90ajwByKa4TvN9niMe%WBOCNic$"
    "qhwQld<S$e9Fo~kP6#4^wHY<x!bQ7AC1A+zk(FVN#sk)tIleA1Bm#ltE)+WZC5Z+ngD(3(OLC^iG-ZTvzc}09W_!2Fp-Eh%uxA#ANCe{l0=VJ__!Giv5Z~%S58-nZVTgC$%StoMafG9|Fg*l>1P=ij{H-n+K#ewc@S)g7_aeE;COPqtNN2fp3E9Xf{W?zUH^#8ri2>t!"
    "$b<Uz{cwjjz}V}d;zZ!_DWs6-l%~o~>I9lZ%msbfN?#AhWnl)h6KI7YSMTpeE{l5!SC1pP<qZU<$_BZ^{fb<sZGK&GR}1Acg6ZQnJ`3)ij@KG9`*Y6FQcKUJ(YwS02(aZJ;`kqd`&hr5d}U+)<U>trUQ~?zotS@{;~tlTt{4);#>sz;zpRzFf?VO?{rLXkygkEBe>X`n"
    "gQ836UYgt?J17Dc0SrPO!Zin6_LPD!U>k%G4#+_MK~7}Smv)W;$gkbb*CeEjE(>Ys1*Ug#%<X=e+kd{kUyy7_*!}ShT!IFE4hk~Tpl0km?EiQ3_m-#ie7It}^ei@(g?r!4c2tj{9g<=6FufAVcESa%XcbLmwH&A_&A?%VLxxn=c{@^&+vskURG$}4byVl(lb5dxd-jc="
    "ml~SWIL>4r9;inO!)=5RNCA+4w2Cttr16@m@HmSB$0KDz`iWxu&61%<l!vy+k+*I7J*=nOYK*^_i2l-umch%||7&uk6KS3ZMVy`(=H=Qd{Dk9F=t7R41cz&@W(k9aG8_-+Okl{~77rhx1xg-#X+sR7R#0sIt!1?mmJSwFnd9I6SPUrDD?Uu06Cg;)%b5?i{Dn1&0u<vg"
    "ppqYZs;i6Sb+u+mkUiRw@OHEm8TXJ!e25zYj9J+z)}mh@nA>0W3(q*H&o1N>M)FWP*!;82bt(ZHvDFtmQC<HJx+&N)q{8;RT#cv3u{|R{Hb_fMU>eeaz!*V=10o-n>Po?{{_{txLi_!&u-ShX1@zkXmNwLnCpYTT!{nb&ZOkbakMIHnDlX27AD*~09*f6!ih}VsI#VT~"
    "fP4X%THw<{k#;1DLv!8n#v&`b<qd{s$FDU*r<dD9Dv~N&J9}zJ-+wk1&_6bg6Ag^-U%ADaLO&ZQ4QvtcwA0rj+@(g~t|10*F(3#K*f>6sWNjo3MAAjTydHac`^VyX(|9WdjL-W^3{0F{ykMWWfHnm<BNYs`6P2rF<AVOgxaqLHY6@Dp09%X>&~J+vni7qY&=u&q7%;)*"
    "mdk6mzc25IJ(COAR3bm>R*Vp~eL=7`RmxS}y;6YLZ<F_zsK{$AVzG2ootCz7eJ%kc5wgP8&`02<@Of0gQvuxO<G~i<M2$)eJF}GY$PXximS!5fc5$X|4aZoW?}9KMI$9ii=J{9+STYJzDsttdv^J-n`%1D5IkCq^<ZKTW|CiDkiE?`LI1^@g8nMYQhkqPKeb+sIKWwY<"
    ">k+kXWL|x(1}?w@`?H1v&6ICf61H3j?k+i!ARRW*CkAwc`9jcvcAR|bX0XkWKLE{$F;<{hMTF7;m?T-u5HRLgh)7$NXgV(wFAwJnSQae!V3Tj&WZ5pt5pr0HcLTe^M@ceA3h;rMV`M9QPqY?81ysWT?^|bpaT+}Nv@GWuZx13z?=n|z>p;B2(w>j|1mTd>O#YFiiZF+R"
    "ru#tzjzL->rRRG%x&u~@B}<sdW?m6l9Mo4N;#UToz-3!*YX~TY)ch7pei)cX5V#+IY|+pdJtOACRabv%#9T!pDW56_pnR`hr!X<X)01^yFw*e=W(fI0P-s2#khWsrz8(sChNgaa#uYeVfsEmfk=f2v-s<ZCqs{0{Ee6A*D8#m=A*dCyFv<CRFdrDnkk`XQk=(JQgN}&q"
    "e`IX@F=FU=0D(a&N4V-da16Q#465Jyw~Fe8Ac_M3s4zq?0|Y*6K>|U5GDq)E<9IVUO;hBNfn<wR*+U|YUNKxKTzF{siYy2cm<`Z8Pu9yzz=1p?O(Wn~z5xITi)M>?VXn^oq8eR>sD_6`@2ZyX;5xD?vfD?y{s-xZJB-56r=9fQoOjuC`dDKL=+2a9vk!Y#EX3%L%9E>_"
    "8md{%S@k`2hBf|%Nyb<s`8WjTgCHUX0KP8jL^Bz!4-A18!MAQF503%*9u?n3^p8;oqM;%5ZV6v0gTPrOuT^)Mx?aP)tmF=Vh5i6&3J3czoiEWlTArXV<THk8nSjscte)Qda-o-y#<Fr4%zV;3%J_SiExRMOAiX9{a6lyesUQe|0J?^(8~Jy%pg4{8(t81KxmLSkv&s_F"
    "PVUyFJizc2hmG^noDBC8bVz@K_OW++P3X#VvOJzBv9kr}z{57E;3P9?4~q?zvt`bHp(<Lv=H^!zdOtr+y50D&=NOG9Zn9FD{kn!cOop{hr#*LAM+}=BDkVmgO3H(FyWtF%laEue7N5&3h_S+1qHY#um+vbsezPWO5dDN%Gcs>dJ!M8KRyr|yt8$20ujeRUhXkFS8-@$X"
    ">)JI!_V#m`Jo!w}r6F}Ia&$JKTBR@&W;`F=3Q7J4UhWJppotD$nW0d0Js6&V)lmil0@*`Y+X&8}vd<K>NwJB{LZ_2}K&TsKfEk^HgF5!kPA@LEF1Qd_B}F(H_q@)Q{hw}-ycl)IVU9L1eyKbAb@g&NVd<E%+2i{^ktR&$HNy){2u}(VJR`VXy$+rvBI}cP=%oe$&V)nU"
    "_&GiWQXp&w4nwmn!KE<5D-{k`aAIUK8ZdI^i2yLC0%CQsYaoHgHo+kE9@$2#&O#}p1;>My$G(>zAP9f}ufXnO6_RPywI&)G@C8L8?>ZwAke?Vnsqu73Fb6T7iZ4U5lC~j1UJ#%-1pGcp&S3u!&t|4k3d{j?e2ZzmMl_hgQ-b{0wu}O$K;Rw{l*MfyE8bzk-!Zt?pxjGC"
    "?eU(j5mv?=r;nZ|tzh?%2~3EjGce8c0GnrKY?<<i7=_1Ct%t@_8BanxcnSfGoQ5RV@^_&3cG_8edhb=qdo`PI4*7G=OO`gm{I9CMQ%(@!W-`KMa@;seWDaG&_GAp-1@dmxw>6pN8t#TEun&ZAVG1_}EIdg}l>z8fyj_yc<zDmw00@Z>b5+Ur)-K=^Gxf14^s$AvpBS+S"
    "g+7B4ClI`YVFqBk6AVPPmHQh(Q%GuNVI`nBf;9Ht;za%JIY_mryCPQn0C*bhuSdh9#_^j3(|ofyY*b%C(X~AWet2>w$7-rD$dN~|{2GD~od^oBjkDv^&o%iSg3Hdt^Fv*X=y_-z%fr>hzTS_i*ef*JV@<I(+YFlJBn^IF184c0Gppd>`LAL4k^3s5q0n2uV-cd(n2&Tt"
    "4Y%>1LH?dEN@tvFgHX~)>(T<O-HXe#8nFd2^7l`7k<&SdXLk=%UE6CXnSpj~_MMa2!2G?W6az%T?dXzEcY<*kkz_2TMlUj@;uN;d_@)rH79$BtL5X+TdfW!d0f=}37|;7mt7QNJkiiL?A&`p+o4ePzPW^yj%PJP3>(j##)O?QSDY;x<T|okR5E()P=MZ#wxH+ega@QE^"
    "F^YZ*XdoDa+WgBmD=bvgCUJJL*v0g9WS=0QW6E&u?Byc$!NgJaF>IH%J3%GfVNJ=K?|@0{s4@*~M!%`+n|;5Z5e@W0RuUxP)qew4S2mF}VhbY8vDKeecj>mgGriD^@9be$c2oDbde02V&d<gwur>S?f*_+D_l;paXTT2~{9?}B1TDee3I}pL4tWnqk=GeTEb=}oaPMxv"
    "*&nOmz5mD%C;vJLNB?g<{QG>@_4>E>XZGj6=2<;#d^b=4%!pZ61!G6pK1GmAb)P0a^{^a$w4hr9anw1{@%F3E)-_U(%Ady^1E&j`a;W+@_56Ka=PkrmtG6s!SJYNDKP4F~T+FC)EPkjT&6X&(^w4RwSL)jd^zhze8E<@J8G3vow*MPwV=|)NztW55$bDHqYdo4K57_zY"
    "k$A>l2oLM|meR)wezZOOn!Z~qGwPt-1TAFP8W(A+%{gJm&b|Yy{Q6{_E<bi9Of>QwDg4=(Tli$kkc<7qIYuc-tr6P4V;Te@*DwiqXBirAMxDR5l#F--u!Q0r`7kt$v=0HXa^?6h5vzpTpSfckIX_>%vEji;Y@zP_1evHB{euqDI5v!my&&D(VC-&-7UuVDLLsxS(xiF2"
    "c9-tZM{UCEJOb<bBz#OhBL4w^dtpH_+DQ^y4f`<E^dKafA=?HQq9L3xfIcC$8j>!F(-fj#hGIaE)BzFd#Q?;179=ZZ>^Sl1@N$6iy;tDy{e4(KW5(@3-<7a-2L_@S3{S~6$;@O!<Rc<()<_yo-ey}h0AIm?1@e~}AceUw3c{lJlaA=_<g_|{@^1`4X0{xi_20QKc&PaX"
    "!q^J<P5+OGUQvr2Q#LQFfxl^s`pIg_6dU@THJIXw26HTT5zBu8(<o{1t_^YVW1r83F<<n_LYO-nwxxDW{kIdMN-Ez&-lBn4r>hF7#?4||)IKFHz`(*#1PuRuL=1ce1~^6*h~m-|)(uDwfhq^RY?aIidNE|g(DIbV)@#0Qk1u>e5IG1?G0PiRPWEPQ)QhPB8rkSMtNR7s"
    "9Eh)j-6i<~7}g+Due8cQAP5n{j~{^*e2yA=ETG1WyKV#g<%i<~4D{^(TehEp06Fb04ooxf&C7hp#B_v2P!!)$a>xOn&?b#0*X=`(d~>$;aAO$JM&!s#7ED|$856RO$%fzG0pypr;!dyT<$!w7<`KbPDhE&fy0q9YtV*|xc?a@44(KHqGjJfDHZ_M>>X8uPE!AaR$AH^>"
    "WI&JQp7_wTf83nD#tklEV*U+O1!s_7p+JZN1pFGF^P-osLkx)8EpRhm$`Lb@H;;oIWK@Im7&LbMls0epr(;&x$tm?RT__t&CK?~MA>1bny^cL><6}G30e7m!%}#~_6cDv`Pl1B{V>8*@*o3f1@~<u^Q{AH36eJiHW|{!43=Rz{r6NqOTiU>kGiAYZoE;c8a<)K)25|U&"
    "s0>x(B5v2a9s2{t_)n1XkG(jxaJI%Pj%V=3InmC1dwkakgu`orlA({?2ii6LUIy40NfEE=yqzBWOJI3Niv1ye_AzB&gO5ID>ZP&udAr8aC>TR=LMQwWmU}EH%!~#NNxwZ|YZioPa;Ip0Ulhw|C`BBI5SXXv82yyPH{*w*L8n6^IA}<G@f_O11JE_VL^Lq9C^IGky&pTI"
    "2v3;+z#IUDr_V9i3U5f>^SwEA_^bsPXT4TC19&oFpf*$&#`BFBN0u#Y12in&cI%O1w`?>f7vbVMTcfq$tmNMpcu~ggXmGM&{b>+PfHN4PgaLWa*kD!2>>9zFDi6-qA+t!E2;Mz8dh9qbYJ)EH0)X@-HdSL)MnZupVOt_NVx;<b_*Xs=yy=N<I~hMP{-<#9a`LC`?!dtU"
    "6WyeAmGLozj{w2Wj@qbX*IvAurroAczZ*tmA&Qu7IN0Xgk-41F`az4WBz~zw%0e=$+3URaJX8KMG~p^XgsBD;Xc7cj8mjN{mBzy%05pR0V*fTO7TO?U;vE+Hfq6xphK4N+z_8G0v$p-UK?VJIQ-;TTi7LaH&4As(5M&~@t~wMGZOS(#DHiN@*G9Up;C<XKw39h=p(liI"
    "u(g{%7VWu!L`U~52VNwX&Eeo`!<y?Mk>G<hJX(@VLpGzD!m*3b0uFRV^SWgj-!W*w8oYX{?HBe73j4P$6S&W-xIV9Wr#bo|SFzQyGb`kV{w?*%_JJtmSKPwp-1?4zckI!bI=JM`6Es`~Af%&*T7V!3E&K$0y#2#L_}SKTgX<7B4YoGn!>mK|{UTC5mVtgK4~_uPoSFux"
    "PWcPT(Zvo=zvf6ICxb=}Y{4u>AqT;%U79>*zmI>NZfOd17IFqm6tf=KIvNgWv?GAePEV#yTJrmTxcqzd@busqu+^?(Bw&FG%_Z>e!J7}G1=iPdoGe-!UigL5H>7m63P?+}`j5K(;`x0?A%8^ZyW>9khmo(RNA!^SKZZxRub5XqI0RO&rxu1&7LC2R^y=B%Z<(>E84PF7"
    "hRL{l%*kE`Lf{u1mtx3sKV*Fce;7upeh`!NgkC{+HVsAt0KynSBGf^GpebyjNcLEiDKNo<28S6?ZFq3<0EVH@VA*73r$GA>853Z}BOpEvW>0(h4VSk1Vy-*2=u4vlAK7RafisMvby0N~t|JW_V^KUd=fV&?0Jb#D8eHxuBonb=``*TuoDUc@mDoZaIb%TGBH?3H?BWq^"
    "SID>6Jm_Y(=Y^YgggUP|=J<mQkIdlO?SY#h&SHNV(oA=)^?OcpRL1_xkgXW-gj|8LA8cHo>1sEErARM|zJ8TKfp#!~z$d!mn3x$F2_F}AeQ`*dOA2%bTKclkSRH<>i;9r}2{Clgd~sm!ttkf)utAkTqK!*=gb;69HX8i~QdUA?5XiX{i*+`wnb4>v=GeS&s{%=9)#Pl2"
    "RQb4}i^zJ4rFeqD`p)7-atX$j0WxWx8ATqlw)B}~xN8liICH^mShPmqwdIQnF4)GjwB;|To=j<A^rGFATE~ECo7}n{7;C^J3=8ZGUpJK;VS+*b)Z$0R<&e$~34rz6gpqie2mn-c<-d9Lmb1d(m}5|!{-H~TwW;Jxy;X*Uj84t=f~}}?cqqO%%9r{^od!Xt&5-(vW*ZxM"
    "3j=SoxG|@doSeJ1)?b|mJbn{&$4cDL?PAGO_MNU<20rwJ2#j%1(n%rPu+F|;c-iSRFXa|@hB6DeMFfhR#u<Ic>Sd@B;HJux$znVnN7j>udmv-6geHHx`WOtBC%kXJ+b|Tmmc2wo$04gmdJAT~gQfY&k7hS0j{I<?EH%cqu>EO&jblz0zT^y^@VzW<?h}ALD?aSHik-wb"
    "+S<|j9Wl2zTd~ImLvmw~QQ|v2a^mvQjPK%waiiG7%j2#Kyg}yq4u+w4{7#4qd`3l@tssE=f=nmzQ-TmJ8^#_Ejm96_O<qvdieR{sC5})NF^i<Yp3dDpA0W}%3+Xno6uc~;@gOIa_9_mYuHdgBei<l{P*AS1dk+r%5=npw1t)Pz2DCChk{AXYI}=kfeL7fzf&^%w8DjTw"
    "d)rF{G0J@J9@PA5svKz(20i(poC7!-hR_HC1sq=w$*qw$P{O#)g9_if{$_%PedFX@(5MI1v4a(0ONP#kJgtQ}a3AIol9`LIjWA((&}r!_NYKCQuG|!uVMT;V&+~vE3)yNug3m}k?=^h3oqT^fAb!ZS$^ch%ZwCb6Y6&Qei}i~CgmS@9I!2SE&}^72=E3wegQR6&nEOZB"
    "*C~E<1PEN3-S;u$@{S+2o4dvB;SCBM1M+@)-@gaLF8-U0Zq0%JX3EfhWv;1&Y`jGP#X?J+fP!H6)y?J>DNp2+F1v2Ez{p<5=5cPCZQp<hA$#SdH7W|!8f0S{m?Mb*pTkZ#W^>*7>E!Wvn*Lae#$vF<K^FuApLirE9l9NgGgs1*lLDmV3lPlE%bChfYoT#4LIwbUZbkvC"
    "^>)T8ty0LcdmY?1h4^4dVo+wv&QlA0WE!%EjDYqfoL*W6Y-!FEHNnZ`btjrZ^L@EFd0$3EB7Tx_DfP#+lk}d@L*R@?;sfOIBwdUhIxvQqGs;R1jF4a#SQ#m?jqYM@Z46_2$6&C6oq}ph7^GxC#N}@FcrEbGJVZ~S-Zz9yj@<$RDNTmBLoJeo#q~LJuA$^*!uWs~lIeb}"
    "OLW+#RHo_<JwIXhaeQ-YC+*`M<73a|KOzs?bFqQD0W`$Egg_n71Rnn^dR*J^`V=r|;Lv)!{c=^Tb3In1cL4$vBNn>4NH!YpencU7hP^3)@J#(X@O*|YVUUA)ASA&7^2k8ED?pe-i9W85N3TOxo4mikYqe32yAmd+E1A6P3vmqvb>Z;9-u5f5EO_up35^|&hc?|*5=t^V"
    "6W}`v;%GawV1EtBA(szud<N0=EAjL{p+^aMU}g3(PH6V2qe4X|V6IvmP~COW^QOky9e{V1oiEpxqnC#1c=Y{Sig;m%cEgE|tkGs3lfkAOn{1riuwoDU&>>9mdql&_uhRyIw(=5=_p?e-A=b2k*sr^^fFb|_pie~L$2apcEFp0G_Ti&I$mHuQ_)qHvID8LF)yw6guOc$a"
    "V{A6<EM~RDtQj%o>O~+1xEF#~px;6<hj>8s$Z4?7zXIm3b&X@!S~H1<*h(fG2GI!L-?cOAGd?Fxm)NLiVyt?22U_4_wutXvB_%#NL9z4(-pGW3K^*?9*gb)*bWA<)8}x0IcNBG+$gvX{L@UW??E3j)Y|on(pFjK{{ZDtcWsuxUtU{u0k~o=TPyYj7m~2)bEZ&q`6deaF"
    "A3Lb`c73{f-tHI;nHQrKn_Qfp7NLX9h%W={Egx^&1}rujGK(A{l>#CWKB;S5&dxxsg3fs}WssFwpg0W7B12T61s#^DlR)z~ypuug1rf%=J+;<)9hW)BiJZSvziXebL>{N!^e#D<4kAeIj1qrrBtW`0VaxxYb_7mgEXNb0ELq2%{Ok!>^jEysXMXr*D3Ma(a;!l2#kMyB"
    "pkyM#HFB7C;Uhu&HTOVjfOU~xK}IIMp^1#W5VvQHA;-Yn`--AgD7X4e>e{*BbF^Q90HsV!+>5R#78W^h3`i6g?EF6Pb6D5<R$%nO469m1bB*jlq<BR4f-lg8W$3<K-2=z1Z@I&L5aNWKP=*FNCIIL`h6xOJNJC=y*vJWR751i*-*Km~&2a@Ofqyw>l8ys5OQL|w0u9o`"
    "iy%m9fsN;e%|Qdm%G@K>K_FUZi(Ew@E)gH*r;MG5SuO1r7TpNA5}_b$cE(qNg|P!BFAZei24O(Z|326&CfwbbF3j=<0SH2HLPi-{Lfls;ZzK!10v@riPoY(^!`N(YFs{zF_J_w+&c%j9LUx&8?RqRwWVM;)4S`O>+-C?4hNZk74U$3CySQYi>VkTw5||qr`>)R*jmjI0"
    "9f}#JTM8F%6EAZ}-Wkl0rTz<2j)r2z+RSa}>2zB6b?mRZj{7F194*z~f5p8b_2b$VuTWuj@L>1YBzOTsCl~%d?)b0UKv&<K^abOmQg6qhTqCuZVr)T_Be92N%Lq`!`nAPf_Es9*^q^pH;^D<$45Z7LiAzA~glSh?jT5K`my(=FQzl&bh(QppLagKt3!rocMqo!CMOm6*"
    "Y|Qu#z@Gl=K?8Q?CwDn$Xk(I*^RNhv7-H7dk7A}hXB*tA{l~!3SD68Hj=<22SzWwUVWaJ(3vGx<Y&DqYS`N;y+|}m0qaZL|k6+NR2wWD-e7a)mUH9E?{QzfJax0s`ygM3EMx^);@9T%N`e_gM&2qm09_v9lOt$9)UC)L}bau#p0v$mt(JG%Om~ld(8(vRt$N<a@s#Cd@"
    "=bJi-Lhv&90K!{G50wP^>qY(SUFASd;Ey%?P7!cz{BHj_uGrtC<Y-&p+rF_{4p{8Rx0Dh))QtOK`{$3g-Pp@O2$01>!UD{ZWkqFS4C#%mA;+<7m^e1z%?+jHBW26gg-{5_BMNVIze))0m}VFb(HJ#~(Q)K;)!0>I52n9<KPBI*gP#TN4e~OK*fI8$5m9jkx=)Q?G%ZHM"
    "ZVou$cfxJ0o)#|4bM6hM(WTUMM^f!{UECRRvqh};rq4U<lS^Q5()&Ab;c=UO@5S(DV`g7_KA#S63A7X-_iS4+!qE6+Gt*FXHY1Mk7AY_wD*3-81y|pggM(H^^dSY;CTfScK1<*k7J~>v06;PWrVo5HZPi1Xz+h?lmN0L^HgftVN6jYG{bW<rMR1-!t^TqJ!{jU<jRKnr"
    "3=x>5$a)FYbpr&%%0hmL8E-fTz-T(hap8cl;W+sEOf7~-FpreCYCC>hk-w8IVC%88CMFT=lX>0sYn8nm;`bX92aATd85+8DGg}8^55<<oLI59Ar@V-bfp0)Scs?5|jbA1%O_u;eSqOt5$PiMZjRiD^!YAaARDWCx?Suxz2;f&@0cz|pai5YpE_*=&7ms7}iyk&b<d7Ho"
    "Abg!%8;pX6!BRlMorR@O41-OP1>6A6W8RT)JR+z##v4rw^2K&?Snv>;9KeKbMp}9dXiwf$B$Tln_BQn5E@e40prN&3$#w(8lmrY&8ML63qrO>J&tI<Wh+)j{=<g1@!&|42co`tqKN0k1#ZHX+IJNVmOH_;zji&GqgNcway0r{#QGL{fm)(|kfQxC{`Td63_lNaAZy&=j"
    ">>(72*;>sFY!_(Usbbeb@<WGoQ~*u>YcW{-@(@SAh^qaDDa?$}hv*w1hqBI?t$SwZKyDTrwBj`|D^ouC@L2!=A_QGBd?kyyVSutZu_V-})$+u<Ds*QIBskas*PLy8CSXxnY>La;1IQbhfN%PI*P%XAgaAMSB1eaZejgg?aD)9tVq+gSHo9GGU*}L@8yAN329$wPAu*^}"
    "2zb<6MZq{A^Qj2xk$^-mF>^k^^P}pK^Y2Jz?7kd8lx;%0d{V>t$-aaPxm^$_hJ~OQuZ6q@51J510FbnXgSQzAtDc8N2k9(MJrNk^EA2<30Rk7Ll*;PV@xKACI+qTBz#AV7a}<Yf&Ac-yohSy22ea*B&5L5#?LLa=zjoMhL^Kr`6B+!<^<d?IVwFW<(LG3dV?H6`=Fg72"
    "u9dpO12&me1I!~6G`=S+qTEdCY|I!~4Ks*(Q=oZiBMT@X%_|uKz|r^c*SsCl&46OqK-^SjqzI$IYFH>jR9n->iBKT1t7mAn5mB%_uDvo7zfEL0F$O+%U1PI1BRnCL`x<M<qvG9xsL%hJ5MHz0pasHqt9yBvGBU7%K+EV+1CptJhU;zt!GJiXYH&w?27aC-8ipcr<Z(u0"
    "IBQt?D{O2Fc=U~_OUXevc5C(t2`$D8^kj_zRv!J&zxX{%iO0BlHTU3q{O8^!beUn?Cg{5+1&sGo?*(gn$*3FX9e)*b@e4(!?*-_Y0?eTT-a)?VpBKja4Xj)sF(DYoe((v8QZzar4nK<OGsA|gP%kQw%)vik>L}p|L`zX53H?gg)Upf=Alx!e@e&FErb0rTQ7UU))w*hs"
    "H0sm!mfjWd=J1ed7jc<r$tLG1dfuUyml4dirv<$&J7LS_2*|*6dCubVk|n<29hfYIiRg#UIR-2Hu-^~?YRg%+PoVy_jR?D@@GRhP7Dh2|L-}Zb9h%+Of=r-%93rO$c($;+C>b(THW@6m{f?D=IOuza84q_|*glkmqk@azk}m5I0B1R}e})VjSNUY-H^MoytZVDAMy8Sw"
    "7*>nmDfD?|3}!;b789m68p3P?%3>2Hf$GZG$y*VMgBw|npN|<*ItDeMYkU{lA+<oGUYxmH9oy%WYXy)7^EIqI0sS7J-<JYKhH1CjOXEhyywVv@1-;18<abV8LFZO@B^C#;iBDeqtbUeAP;`(OpdvqZm;#1f468f)EUkSy<Jl#XkG|m%KfUz$&>$%G4orxg7X_But?rGJ"
    "8Q>BGL>m?Ur3h%dPp5kIT6hK-->T8<-wT0U3SfJts6d59-#a6t*I#fX79J==+-1%E@;($ADZZtQKq&PNAkkYRz8YIWu*40g1U@gmo>2!(72MyaUo7?aV-vww>Tp>W&5!7!)+O*WoUht3vzsFs8Nw$!;{c|>O9Q1<qmBJ9mjUdoJMWP&c+R{^zdtK~W0f-Hy!)R?2`aKA"
    "LJ~MW+p{trY0RzRNWSxyKQd%8#%=L$<-CXcc75K9yGCy6MBy3&Gvobsy~A79&Cw_^UL^4rx?BO-`HXW9@qq>ZNBE=N?I;i&W+jjupvYSL{vG~Pev-vf8F<GRli+7kA@F6S!MLQP8V@0$QH}6W6d!2$X`kFq%O9_{)7iTRWIl-ug^2wDA?NghWWtEh0+3Z@9|6mMHj-Lk"
    "WO2w+10nKd$QT|>oHB48(*%lswOFU0fTp~svURs`VZJGFUAv*%pe9^*(NUEK2ooo)RDv1D%r!@Cf(6&r{1|-BI`8%{4Ie`h)(rtsi2d3SdV2f8C>2;?5LM#POIbGR*PVjtU<F2mZ{)EySAeT1GXaL(<rH8adFtd=i11nk+Xrli+L(kPJm5H+%>Bdfn!qnUkWu^3Lh3ql"
    "&Hc{(uZfi8w#OR_DBnfkb%rlrNPkl?liRplx8c&U2|R4bDuu^Kg;ZiYJ<x<p3uE?D4&_(x;;|(eqd{iBh5_?yegAn#_KZc?t*iiAi1AM2MMf=a0g;gvL}O4g5NG0&1u$w>QEQ8JSl6MJRPbx?u_C-g)xkdY3CM>AudM=()_&!H78HvO<mOw({1i7@#-3Q4`c5Lb0J?lR"
    "eO?^OjwLnTwk-bT;OG8I6+O%|;61UCu>7OSRaZph2gbelrw%sLTe1iO)Q3<$IBN6x>9YctkP61=3*#KV#TfWnn1fdWI7d>_{*=5rS^iA9Kr&>?8GER5m?4cLSqHRk77zjrF{p5MGw-x`V$Z>I_re&PVNWc6Tp*vJ2=ug8#!)2a9rLl2BsOM~SL@cL9h$F;<oVGQv&KL|"
    "6dk5N6DsR#@ugK7DJXsLK!v#?UdRv@wkHWuB`Zk>1=~Ao9r=*C{wz*M%q%h}y0H<F0`}7Uh8#v1G(!)V)SV<O22^XCKCj@<AHN=o9uhnHv&MUjOP%oO7r;KnJ~PS8Dk`?O7JI}j8Fw%>mee93(h@^${gMrh77~Y`p+urEK8~CS2yAmA9F#RySA{-wm7rj1z>A#TX@|Tt"
    "&#w1xy{C>lAGm*^PtXm{E?jPT9RPqxOUwCR$amV06aIrGz|h#-83zwWhuPihECvlPV-fXRQ^!9!gBT4Nt2>T^^FOqY-@{|jl<OHr1jOXv#r?t4%fz^p5CM)FH+@?fM@WcdJ&$4zDN$70A7W5v@~IeaL+h=$SgA-F!^Dm;;r}<zPuu>V;Me~<AJ~85X)od`vOkEB!bR&H"
    "v4IF)Lo?m44dxSP)zDeWHSYz)`JC$m-uBDOc(gE&h*0J5e$8kTT(8)VF!Km%c?b&dej+VIXy~unu#Lek?Cpz=@%uv4SaX*7?%rA$eam3W+ZMES*S*4U;sMzv6{kJIVE1s<<oFsid_%E{&f3JhZRsXVCHq^_4~-$)W%27>F7!)hNVnlK*5AEgVu7AFX0~U%hH)s>)LKQ}"
    "CcKA`RleuVQ?!~k5wXk(+$6$vKLiZ$TP&|V-)7SyI#h0Xmuudz@Tb8K8y;3~gv5FCoDlYScpB!I^hom_%o6+#3_<nSn#YH|V7%PB^(-POaBrIFL%3>WA5nwWIU<Bm0*LcOIZ0giXtGC)o)azvG1#!Ih3cMxc&{uD{D4FQ?=X<C#=Cq(F39xLxq7ha1Q52=g6&>GW7Z}J"
    "*s*mWwb@V%EYz+D1rCN010$Lkx}FnMBEd+GDy&-`-eG94$sLzXg^A&_#9{GLy%4k!7v@n}ax@r-F7@PMz>wW+5z-c4H^nu8)}EVoLaQC_ia2ePRz>)0v0((lt6nHHLj&3#7<vxaal;PZ4Hj+>S9gN5q|*c##xcvn3AdYiJjPiY>$9||o*m@~hqXTf0uOz3=U^RsJ$6YL"
    "MPoyBW{&Iuc>$F@&Hzr<u*RAk2o^<!p@jh$gj|N+>+`@y4|jXq5GZ%4Ww6j90ti7@Rz^HSFy@?q%hlYgY<Z(I%sgHO1629T7qki~2oR7%WLP`oJy&llmTC_Y?{OH+At7kc_5>)>c@Y%7Y)D)0C`dYda@|>pivwVQ@v=nq!N80n$Ou0;NZxggR}p~i5P1si3v~&D9a!p&"
    "M;P!!q|kJ=!J*dK@dI@a4-Ewkloo_nF~)5n?IX<(4_JGsNX88|#wUZs*x9IirFb=j4d&{{n;nP<3+dt4QoMqE9nJ*_xyE3UZ;Z8CS@7gQHLz>oN>oOwfYp{$_6E1vWSY~aw1Jnm1kAzcxeO;mmnxAbcEhGXAko!ial?Z_KzL=&-z^Xw4@j^_vl+ZWPGd+XEqlYy6}~lm"
    "5Le#yx4yw})tn(2BhlosRi$Bj!$qA`9Fx{h5WE#eIq?|V0>}>&7Ibv8dl*iZJ`87|b!M3Z-dsQj6E$R1A%qyQq}_{F=&w>hLr=-YL&pI}XOkmBs5B~^ykIq4M}~z)h^UxkViEe7!=R&-saxQ~!QkNoh;i}D1lAEygsFuFjl;oZpsg~&qq_JS!Y7cmN`^3~5=WqXF%v+N"
    "VH`plvXRh@b>A9cZwLgf3$Rjy0$rm|o%8m}s0|M=Aan-}Lx|%lyn{7JdYw3{0)c^u#~71AtV)<SD+r)UC@{GY2wrrnLIhe0!X6r^c2d+m0}iE-ENmWuOwdFWN)|GhgmOlYsD^kBKo{V~XHpH32m^gffuJ;GbzF2Bx=OdohQnG|>U4q+L#bYQ<%8Fx5L$BcF0h4{;-lE-"
    "AuSp2c}~HL(n2utSXJT#>F%}>w3LqAe5~y3cqT;x&rGY0cyD&#vs=j!4eAB>jqgFG`S=m(NMAmieQ@47a?0@*Yuh7(dkAzd-VGDO7{Er2RhYbNi}E*jD-ICzVDk$%QxS~F@nZ;jRqMFcdzxr?(7wDLkB?%5MsnYCe%$t8@gWI^#`u|tJc-XI*t2cgTwZfssF})GcCH~0"
    "dr^AsEbfBM=I1OV5#ywv9Nw@@tM*-u&4?RSwnj02=aELd^I&E{iQL@vu5Wu79zN6F)e1g7?_ZGvt`e?c8hF|B2w8ca^UP-aac@s`xiIVAY`3q7;CvMv&tJ8}1kvw9rrdUVSsNaE8TYkX_mL1{y~mzPZe_edykkf}sEHn(kamT}xn6e#$9UGKW3PvAkFyQDwRL2BqvkK8"
    "FOWRuUwJ;;mE!QW>G<}p&tG4XTY0^&jm0&1t+lBkEU=`o8e2+BNHaC9zpv2i8Z}*ym<(8(V<(IJ?7QKv&%T=bJy#-+%i;0|=MWW<NhAq_UPvH@q1tDMQfVogZcIZbHwh+6J)eiX{fEu1`w%{PK$duZHkV>UqnJS?!9V=>ssHS}FVKod*An~5^9%fi(dfN@OT{Q*f%}h-"
    "cykBb_!GkzHL@OkBBOR((ktn&=eU$&;HA`se{OI8X`cKgul1t+v)p#x<(u{l?9*(^G1O!^7%UiII<FRK240vhF$Y6lMt#Noa%?j!_3h~F-~F#a)BM9E;8t*9(Gix+DB4CiSlh1@>TF><5IK^x2=*`%Fq@{OCW{=H4FkIKY^(VhYeE1lKnHK2vvX&9AN|96B(k|*U?WBF"
    "VqSm4INC6|SQ>wd?c7!m?Z~ZzTM~BXaaNwQHw{+zwz<#yTdX|DUFg5AP)a8Ec_J+V=P$;AD7M3j3~S|B^hs8#WzA3?MOcRWS^QXjQWWRL`^RiDlejI9R-|Dqys=X<e`4B|1`MX@Ie%;71!~8Rn=suUPIR|M9V|Xy){DXmX+{Gl2hd@mRk0BwaVyDrXxbhN^b!vWG(sOB"
    "&sOU{E<yEuhP{siJ?~!+#cVVaPM?(v{a8`&&Vpdnc>)tb-9@RMD}NnA5?oGc3unLXj#&kjsuvZLKuKa6D0{v>Bb|Kw2Y8!AcDP;Ps9Hs9w^sp&hJ$B*T`va9sljy{?D5B!IWKK21lJ*W?>5+TO*E(RHeiulij&*{36#M@#GbOP|43ls3>Hzcm>3b^M2Whdxoq0<63rp3"
    "iG+sOUau{Yx?hvBIIBmbe6&iz+g6Sg>c=haI|a^{8Cu1YDU6V87&4*HK!(?-SH^^NqasTQba^&?_o6SBx;0ElVdN>^R$m`QSE=)ccIbE#kpt>U=BDG3t%?v39kAY7<~H^qP~*u6S{O*?Hf%_&1;ID6jKMn3&BL(5Lu=wYx}6fwGwV(}cDF&{n@x=gaBnmLhvq!LQH6N<"
    "9O1QM&43o%;(Toha6_@rttj^<gf|lQ-NgpxtY#W#q`m`vg~qqN30N+LbLmlS2L%_!9>momMpoK)ls;dyU10(!LJYjtY+2uJ`6QaiRD>7($rgNii;gT%Zf>A=4Kl`_qb%5ohd{UNBvr?nqDawHuz_)ZAwHVR1WSMZ{Qlu;+{DP7vJJ}m;bM%2B>d4_I#_ZC36u^j@U}Yb"
    "ZpTL-Orxg?rrsT`&4Ss}oGyiJNXwL2$P}vX;hb-X))!<~b&4F5R?z_otOl9#E`$k^$dGYWybZCW#n<z)&CWLlVS^p(KI!jsjX4~<e;tvp`|O7IS>MB61~`eD%7^c!eD7wxr<8rAF%o!R(4HjxVVyVF7k-<9@YXKTCG7uWFjGg2JxGJJ%mO-w8ASK>vS-|Q*oPLpZ`h}N"
    "f%@#%dAom4j<7<yW6j;GkgyU3kYm7XGMIm|+}4imy3eC#R^d&xhWHD1@ZEi|h{h56d-@YOZ07#bxhus49sXSuACR!oCh~P0-b#ejE5cn~bZr65t>#Jq-hKH8a18#K-$FBtReV${g^bU)&3Y5Y)4?~$#%Ghv>O3Wv$bI|qp3CvW&*ie!>X=)%Id7q)c;ljWFpL`LC#^_}"
    "W_Gn*Me`lR0z=GUQQjmGNMq&C303z}EeU>U=q-%5Z2k%oCCphLgZjvdN9JV&i&}nnIN0bP9|<aqtsKC|lSzsXo!5y!%I;BFye7=Z-h4O&0J8?VNkg~cdt_k-_CSHiR$mv&p;EDJ%$CbK#kA0G<{Kx*I@QihZZ@#<!?>^AVgLvLL`}D*XtDOTp>l@}0m0RTWPRM`FU#U2"
    "s{Anw&jv}3kC)2C=F?W89ELyR*|5wo3ykfy%~4^y9c)PqnT1-r4DDHX_Otm1<J;)^*fe(B-&()&G8tGLg&8+CUTOX^G#Q%c*7Jpgr-fQi%pnO7j;Y!-x;=ps*<Lr5_zu<bQf}%T$L-i}#2L6Ypl9BWrKSJXB&mkld$YdN`$fOT3D|I%YA8TqG|(_URyUNv$NV{8H3>{w"
    "?K5oXJA%!xm!OLuMC|<vrhHswTEm3sW_<OytJ0utvUIh~ni+E6b=LRS>@^JG9c7BoPVd$8`$)fw=wm3go+sYHI-Y0S79u70wkHmfXBX@SKXC`#lC)pj!Ttx~h8=vrzf%F>{mgv`Tyd(tJ?*G`vK1%u{#VzcS;WHh4PnfjBlrGqhLs-_;4*<jc)g@?AIXtsjhe@Mkuq5Z"
    "28ZL8tTEU1sRN^PoLSiD%KCV@Sd_UD?+ppkQeNmXv^C{OXf?+REltg&s#_w+)pl#*Sgx|%c0h@i{(1*3oBACdwD8&OSLA>4k+1*wyOJrwgn^3vf$#"
)


class Spider(BaseSpider):
    UA = "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
    UA_PC = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    HEADERS = {"User-Agent": UA}
    TIMEOUT = 3.5       # 单次请求超时（秒）
    RACE_DEADLINE = 4  # 列表竞速总封顶（秒），到点用快照，别让佬干等
    DEAD_TTL = 30

    # (key, 名称, 域名, 短剧分类id, 真筛选, 能按演员搜, http可用)
    # 短剧分类 id 逐家核过 class 列表：暴风58/非凡36/电影天堂36/魔都38/
    # 良子46/极速38/红牛30/金鹰30/360的46/ikun45（擦边短剧子类不用）
    PROVIDERS = [
        ("bfzy", "暴风", "bfzyapi.com", 58, True, True, True),
        ("ffzy", "非凡", "cj.ffzyapi.com", 36, True, False, True),
        ("dyttzy", "电影天堂", "caiji.dyttzyapi.com", 36, True, False, True),
        ("modu", "魔都", "caiji.moduapi.cc", 38, False, False, True),
        ("lzi", "良子", "cj.lziapi.com", 46, True, True, True),
        ("jszy", "极速", "jszyapi.com", 38, False, False, False),
        ("hongniu", "红牛", "www.hongniuzy2.com", 30, False, False, True),
        ("jyzy", "金鹰", "jyzyapi.com", 30, False, False, True),
        ("360", "360", "360zy.com", 46, False, False, True),
        ("ikun", "iKun", "ikunzyapi.com", 45, False, False, True),
    ]
    # 播放线顺序同鬼片源：金鹰/红牛播放列表域名国内电信 IP 排前，
    # 魔都/360 分片实测能取字节，暴风/非凡/电影天堂靠后。
    PLAY_KEYS = ["jyzy", "hongniu", "modu", "360", "bfzy", "ffzy", "dyttzy", "ikun"]

    CATS = [
        ("remen", "热门短剧"),
        ("haomen", "豪门总裁"),
        ("guzhuang", "古装宫廷"),
        ("tianchong", "甜宠"),
        ("nixi", "逆袭战神"),
        ("chongsheng", "重生穿越"),
        ("jiating", "家庭年代"),
        ("xianxia", "仙侠玄幻"),
        ("manju", "漫剧"),
    ]
    # 题材靠片名关键词构造（接口 vod_class 基本为空），命中率实测过：
    # 600 部样本里豪门45/古装36/逆袭44/重生45/甜宠27/家庭年代32/仙侠18，
    # 悬疑只有1部，砍掉不做假分类。漫剧靠片名/类型含「漫剧」。
    CAT_KW = {
        "haomen": ["豪门", "总裁", "霸总", "首富", "亿万", "财阀", "千金",
                   "少爷", "夫人", "太太", "大佬", "富豪"],
        "guzhuang": ["王爷", "王妃", "皇", "宫", "娘娘", "将军", "侯爷",
                     "太子", "公主", "嫡女", "庶女", "丞相", "摄政", "世子",
                     "王府", "陛下", "爱妃", "侯门", "王朝", "妃"],
        "tianchong": ["甜宠", "宠妻", "宠夫", "心动", "恋爱", "暗恋", "告白",
                      "闪婚", "契约婚姻", "先婚后爱", "宠", "吻", "老婆", "老公"],
        "nixi": ["战神", "兵王", "赘婿", "逆袭", "神医", "龙王", "至尊",
                 "王者", "退役", "特种", "修罗", "天尊", "神豪", "系统",
                 "下山", "无敌", "横扫", "归来"],
        "chongsheng": ["重生", "穿越", "穿书", "重回", "前世", "轮回",
                       "转世", "重活", "再活"],
        "jiating": ["婆婆", "媳妇", "儿媳", "妈妈", "爸爸", "儿子", "女儿",
                    "家庭", "离婚", "出轨", "小三", "保姆", "月嫂", "养老",
                    "亲情", "年代", "八零", "九零", "七零", "乡村", "农村",
                    "种田", "知青", "村长", "山村", "后妈", "继母"],
        "xianxia": ["修仙", "仙", "魔尊", "神尊", "妖", "灵根", "渡劫",
                    "飞升", "宗门", "师尊", "玄幻", "异能", "末世", "丧尸",
                    "洪荒", "剑"],
        "manju": ["漫剧"],
    }

    def init(self, extend=""):
        self._snap = None
        self._doh_cache = {}
        self._bili_cookie = None
        self._custom = None
        self._cat_cache = {}
        if extend and isinstance(extend, str) and extend.startswith("http"):
            self._custom = extend.strip()
        return self

    def getName(self):
        return "短剧大全"

    def isVideoFormat(self, url):
        u = str(url)
        return ".m3u8" in u or ".mp4" in u

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return

    # ---------- 接口池 ----------
    def _providers(self):
        provs = []
        if getattr(self, "_custom", None):
            provs.append({"key": "custom", "name": "自定义", "api": self._custom,
                          "host": urlparse(self._custom).netloc, "duanju": 36,
                          "filter": True, "actor": True, "http_ok": False})
        for key, name, host, duanju, filt, actor, http_ok in self.PROVIDERS:
            provs.append({"key": key, "name": name, "host": host,
                          "api": "https://%s/api.php/provide/vod/" % host,
                          "duanju": duanju, "filter": filt, "actor": actor,
                          "http_ok": http_ok})
        return provs

    def _prov(self, key):
        for p in self._providers():
            if p["key"] == key:
                return p
        return None

    # ---------- 网络：域名 / http / DoH+IP直连 ----------
    def _get_text(self, url, headers=None, timeout=None):
        headers = headers or self.HEADERS
        timeout = timeout or self.TIMEOUT
        if requests is not None:
            r = requests.get(url, headers=headers, timeout=timeout)
            if r.status_code != 200:
                raise Exception("HTTP %s" % r.status_code)
            r.encoding = "utf-8"
            return r.text
        import urllib.request
        req = urllib.request.Request(url, headers=headers)
        raw = urllib.request.urlopen(req, timeout=timeout).read()
        return raw.decode("utf-8", "ignore")

    def _get_bytes(self, url, headers=None, timeout=15):
        headers = headers or self.HEADERS
        if requests is not None:
            r = requests.get(url, headers=headers, timeout=timeout)
            return r.status_code, r.headers, r.content
        import urllib.request
        req = urllib.request.Request(url, headers=headers)
        try:
            resp = urllib.request.urlopen(req, timeout=timeout)
            return resp.status, resp.headers, resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()

    def _doh_ips(self, host):
        """腾讯 DoH 解析真实 IP（阿里 DoH 对这些域名返回污染 IP，不用）。
        DoH 本身用 IP 直连，绕开 doh.pub 域名解析。"""
        cache = getattr(self, "_doh_cache", None)
        if cache is None:
            cache = self._doh_cache = {}
        if host in cache:
            return cache[host]
        ips = []
        for base in ("https://1.12.12.12/dns-query",
                     "https://120.53.53.53/dns-query",
                     "https://doh.pub/dns-query"):
            try:
                text = self._get_text(
                    "%s?name=%s&type=A" % (base, quote(host)),
                    {"User-Agent": self.UA, "Accept": "application/dns-json"},
                    timeout=4)
                data = json.loads(text)
                ips = [a["data"] for a in data.get("Answer", [])
                       if a.get("type") == 1 and a.get("data")]
                if ips:
                    break
            except Exception:
                continue
        cache[host] = ips
        return ips

    def _https_ip_get(self, host, path_qs, headers=None, timeout=None):
        """直连真实 IP + TLS SNI=域名 + Host 头，绕 DNS 污染。返回 (status, headers, bytes)。"""
        headers = dict(headers or self.HEADERS)
        timeout = timeout or self.TIMEOUT
        ips = self._doh_ips(host)
        if not ips:
            raise Exception("DoH 解析不到 %s" % host)
        last = None
        for ip in ips[:3]:
            try:
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                sock = socket.create_connection((ip, 443), timeout=timeout)
                try:
                    ss = ctx.wrap_socket(sock, server_hostname=host)
                    lines = ["GET %s HTTP/1.1" % path_qs, "Host: %s" % host,
                             "Accept-Encoding: identity", "Connection: close"]
                    for k, v in headers.items():
                        if k.lower() != "host":
                            lines.append("%s: %s" % (k, v))
                    ss.sendall(("\r\n".join(lines) + "\r\n\r\n").encode())
                    raw = b""
                    while True:
                        chunk = ss.recv(65536)
                        if not chunk:
                            break
                        raw += chunk
                        if len(raw) > 32 * 1024 * 1024:
                            break
                    ss.close()
                finally:
                    try:
                        sock.close()
                    except Exception:
                        pass
                head, _, body = raw.partition(b"\r\n\r\n")
                status = int(head.split(b" ")[1])
                resp_headers = {}
                for line in head.split(b"\r\n")[1:]:
                    if b":" in line:
                        k, v = line.split(b":", 1)
                        resp_headers[k.decode("utf-8", "ignore").strip().lower()] = \
                            v.decode("utf-8", "ignore").strip()
                if resp_headers.get("transfer-encoding") == "chunked":
                    body = self._dechunk(body)
                if resp_headers.get("content-encoding") == "gzip":
                    body = zlib.decompress(body, 31)
                return status, resp_headers, body
            except Exception as e:
                last = e
                continue
        raise last or Exception("IP直连失败")

    def _dechunk(self, body):
        out, pos = b"", 0
        while pos < len(body):
            end = body.find(b"\r\n", pos)
            if end < 0:
                break
            try:
                size = int(body[pos:end].split(b";")[0].strip(), 16)
            except Exception:
                break
            if size == 0:
                break
            out += body[end + 2:end + 2 + size]
            pos = end + 2 + size + 2
        return out

    def _fetch(self, prov, params):
        # 刚全连法失败的家 30 秒内直接跳过，别每次详情都陪它等满超时
        dead = getattr(self, "_dead_cache", None)
        if dead is None:
            dead = self._dead_cache = {}
        if dead.get(prov["key"], 0) > time.time():
            raise Exception("接口暂不可用")
        try:
            data = self._fetch_once(prov, params)
            dead.pop(prov["key"], None)
            return data
        except Exception:
            dead[prov["key"]] = time.time() + self.DEAD_TTL
            raise

    def _fetch_once(self, prov, params):
        """向一家接口取 JSON：http域名（无SNI）-> https域名 -> DoH+IP直连。"""
        params = dict(params)
        params.setdefault("ac", "detail")
        qs = "&".join("%s=%s" % (k, quote(str(v))) for k, v in params.items())
        path_qs = "/api.php/provide/vod/?" + qs
        schemes = (["http", "https"] if prov.get("http_ok") else ["https"])
        cache = getattr(self, "_scheme_cache", None)
        if cache is None:
            cache = self._scheme_cache = {}
        known = cache.get(prov["key"])
        if known in schemes:
            schemes = [known] + [x for x in schemes if x != known]
        last = None
        if known != "doh":
            for scheme in schemes:
                try:
                    data = json.loads(self._get_text(
                        "%s://%s%s" % (scheme, prov["host"], path_qs)))
                    if not isinstance(data, dict) or "list" not in data:
                        raise Exception("接口返回异常")
                    cache[prov["key"]] = scheme
                    return data
                except Exception as e:
                    last = e
        try:
            status, _h, body = self._https_ip_get(prov["host"], path_qs)
            if status != 200:
                raise Exception("IP直连 HTTP %s" % status)
            data = json.loads(body.decode("utf-8", "ignore"))
            if not isinstance(data, dict) or "list" not in data:
                raise Exception("接口返回异常")
            cache[prov["key"]] = "doh"
            return data
        except Exception as e:
            last = e
        if known == "doh":
            for scheme in schemes:
                try:
                    data = json.loads(self._get_text(
                        "%s://%s%s" % (scheme, prov["host"], path_qs)))
                    if not isinstance(data, dict) or "list" not in data:
                        raise Exception("接口返回异常")
                    cache[prov["key"]] = scheme
                    return data
                except Exception as e:
                    last = e
        raise last or Exception("接口连不上")

    def _race(self, tasks, deadline=None):
        """并行竞速：tasks=[fn,...]，返回第一个成功且非 None 的结果，超时 None。"""
        deadline = deadline or self.RACE_DEADLINE
        if not tasks:
            return None
        try:
            from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
        except Exception:
            for fn in tasks:
                try:
                    r = fn()
                    if r is not None:
                        return r
                except Exception:
                    continue
            return None
        ex = ThreadPoolExecutor(max_workers=min(10, len(tasks)))
        futs = [ex.submit(fn) for fn in tasks]
        end = time.time() + deadline
        result = None
        pending = set(futs)
        try:
            while pending and time.time() < end:
                done, pending = wait(pending, timeout=max(0.1, end - time.time()),
                                     return_when=FIRST_COMPLETED)
                for f in done:
                    try:
                        r = f.result()
                    except Exception:
                        r = None
                    if r is not None:
                        result = r
                        pending = set()
                        break
        finally:
            try:
                ex.shutdown(wait=False, cancel_futures=True)
            except TypeError:
                ex.shutdown(wait=False)
        return result

    # ---------- 静态快照 ----------
    def _snapshot(self):
        if getattr(self, "_snap", None) is None:
            try:
                raw = bz2.decompress(base64.b85decode(_SNAP_B85))
                self._snap = json.loads(raw.decode("utf-8"))
            except Exception:
                self._snap = {}
        return self._snap

    _PIC_PREFIX = {'A': 'https://p.bfp261211.com/upload/vod/', 'B': 'https://web.feifeiacc.vip/upload/vod/', 'C': 'https://img.dytt-tupian.com/upload/vod/', 'D': 'https://www.imgzy360.com:7788/upload/vod/'}

    def _snap_vod(self, tid, e):
        pic = e[5] or ""
        if len(pic) > 1 and pic[0] in self._PIC_PREFIX and not pic.startswith("http"):
            pic = self._PIC_PREFIX[pic[0]] + pic[1:]
        return {"vod_id": "snap:%s|%s|%s" % (tid, quote(e[0]), e[1]),
                "vod_name": e[0], "vod_pic": pic, "vod_remarks": e[4],
                "vod_year": e[1], "vod_area": e[2], "vod_actor": e[3],
                "vod_director": e[8] if len(e) > 8 else "",
                "vod_content": e[9] if len(e) > 9 else "",
                "vod_lang": e[7] if len(e) > 7 else "",
                "type_name": e[6]}

    def _snap_list(self, tid, ext=None):
        ext = ext or {}
        out = []
        for e in self._snapshot().get(tid, []):
            if ext.get("year") and str(e[1]) != str(ext["year"]):
                continue
            if ext.get("area") and ext["area"] not in (e[2] or ""):
                continue
            if ext.get("lang"):
                lang = e[7] if len(e) > 7 else ""
                if ext["lang"] not in lang and ext["lang"] not in (e[0] + e[4]):
                    continue
            out.append(self._snap_vod(tid, e))
        return out

    def _page_slice(self, items, pg):
        # 壳子靠 page<pagecount 触发下滑下一页：60部一页、pagecount 按
        # 总条数算准，整表一页返回会一页到底（旧快照60部就是这么截断的）
        total = len(items)
        pagecount = max(1, (total + self.PAGE_SIZE - 1) // self.PAGE_SIZE)
        start = (pg - 1) * self.PAGE_SIZE
        return {"list": items[start:start + self.PAGE_SIZE], "page": pg,
                "pagecount": pagecount, "limit": self.PAGE_SIZE,
                "total": total}

    # ---------- 数据整理 ----------
    def _clean(self, s):
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()

    def _is_junk(self, v):
        name = v.get("vod_name", "") or ""
        tname = v.get("type_name", "") or ""
        return "解说" in name or tname in ("电影解说", "预告片", "擦边短剧")

    def _vod(self, prov, v):
        pic = v.get("vod_pic", "") or ""
        if pic.startswith("http") and "@" not in pic:
            pic = pic + "@Referer=" + prov["api"] + "@User-Agent=" + self.UA
        vid = "%s:%s|%s|%s" % (prov["key"], v.get("vod_id", ""),
                               quote(v.get("vod_name", "") or ""),
                               v.get("vod_year", "") or "")
        return {"vod_id": vid, "vod_name": v.get("vod_name", ""), "vod_pic": pic,
                "vod_remarks": v.get("vod_remarks", "") or "",
                "vod_year": str(v.get("vod_year", "") or ""),
                "vod_area": v.get("vod_area", "") or "",
                "vod_actor": v.get("vod_actor", "") or "",
                "vod_director": v.get("vod_director", "") or "",
                "vod_content": self._clean(v.get("vod_content", "")),
                "type_name": v.get("type_name", "") or ""}

    def _dedup(self, items):
        seen, out = set(), []
        for it in items:
            key = it["vod_name"] + "|" + it["vod_year"]
            if key in seen:
                continue
            seen.add(key)
            out.append(it)
        return out

    def _extend(self, extend):
        if isinstance(extend, str) and extend.strip():
            try:
                extend = json.loads(extend)
            except Exception:
                extend = {}
        return extend if isinstance(extend, dict) else {}

    def _filters(self):
        years = [{"n": "全部", "v": ""}] + [
            {"n": str(y), "v": str(y)} for y in range(2026, 2018, -1)]
        langs = [{"n": x, "v": "" if x == "全部" else x}
                 for x in ["全部", "国语", "粤语"]]
        base = [{"key": "year", "name": "年份", "value": years},
                {"key": "lang", "name": "语言", "value": langs}]
        return {tid: base for tid, _name in self.CATS}

    # ---------- 入口 ----------
    def homeContent(self, filter=False):
        hc = getattr(self, "_home_cache", None)
        if hc and time.time() - hc[0] < 300:
            return hc[1]
        cls = [{"type_id": tid, "type_name": name} for tid, name in self.CATS]

        def task(prov):
            def run():
                data = self._fetch(prov, {"t": prov["duanju"], "pg": 1})
                lst = self._dedup([self._vod(prov, v) for v in data.get("list", [])
                                   if not self._is_junk(v)])
                return lst or None
            return run

        lst = self._race([task(p) for p in self._providers()])
        if not lst:
            lst = self._snap_list("remen")[:20]
        result = {"class": cls, "filters": self._filters(), "list": lst}
        self._home_cache = (time.time(), result)
        return result

    def homeVideoContent(self):
        return {"list": self.homeContent(False)["list"]}

    # ---------- 分类：锁定一家接口，攒满一页再返回 ----------
    # 旧版每页竞速换一家：不支持服务端筛选的接口一页 20 部本地过滤后只剩
    # 1~5 部，列表太短滑不动、壳子触发不了下一页（点进详情退出才又多一截），
    # 且各家排序/总量不同导致重复漏项。改法：一个分类锁定一家接口，内部
    # 连续扫接口页攒满 PAGE_SIZE 部才返回一页，状态缓存续扫。
    PAGE_SIZE = 60

    def _cat_queries(self, prov, tid, ext):
        return [{"t": prov["duanju"]}]

    def _cat_new_state(self, prov, tid, ext):
        qs = self._cat_queries(prov, tid, ext)
        return {"prov": prov, "tid": tid, "ext": dict(ext), "queries": qs,
                "next": [1] * len(qs), "done": [False] * len(qs),
                "items": [], "seen": set(), "ts": time.time(), "failed": False,
                "retry": [[] for _ in qs], "fails": {}, "starts": [0]}

    def _cat_ingest(self, st, qi, pg, data):
        prov, ext = st["prov"], st["ext"]
        q = st["queries"][qi]
        if pg >= int(data.get("pagecount", 1) or 1) or not data.get("list"):
            st["done"][qi] = True
        for v in data.get("list", []):
            if self._is_junk(v):
                continue
            kws = self.CAT_KW.get(st["tid"])
            if kws:
                hay = (v.get("vod_name") or "") + (v.get("vod_class") or "") \
                    + (v.get("type_name") or "")
                if not any(k in hay for k in kws):
                    continue
            if not prov["filter"]:
                if ext.get("year") and str(v.get("vod_year")) != str(ext["year"]):
                    continue
                if ext.get("lang") and ext["lang"] not in (v.get("vod_lang") or ""):
                    continue
            item = self._vod(prov, v)
            key = item["vod_name"] + "|" + item["vod_year"]
            if key in st["seen"]:
                continue
            st["seen"].add(key)
            st["items"].append(item)

    def _cat_params(self, st, qi, pg):
        params = dict(st["queries"][qi])
        params["pg"] = pg
        if st["prov"]["filter"]:
            for k in ("year", "lang"):
                if st["ext"].get(k):
                    params[k] = st["ext"][k]
        return params

    def _cat_round(self, st):
        """并行扫下一批接口页并入 st。取失败的页记下重试（3 次才放弃），
        不能一失败就当到底——那会把列表截断。"""
        prov = st["prov"]
        batch = 16  # 题材靠关键词过滤，密度低，多扫页攒满60
        jobs = []
        for qi in range(len(st["queries"])):
            if st["done"][qi] and not st["retry"][qi]:
                continue
            pages = list(st["retry"][qi])
            st["retry"][qi] = []
            while len(pages) < batch and not st["done"][qi]:
                pages.append(st["next"][qi])
                st["next"][qi] += 1
            jobs += [(qi, pg) for pg in pages]

        def fetch(job):
            qi, pg = job
            return qi, pg, self._fetch(prov, self._cat_params(st, qi, pg))

        results = {}
        if jobs:
            try:
                from concurrent.futures import ThreadPoolExecutor
                with ThreadPoolExecutor(max_workers=min(16, len(jobs))) as ex:
                    futs = {ex.submit(fetch, j): j for j in jobs}
                    for f, j in futs.items():
                        try:
                            qi, pg, data = f.result()
                            results[(qi, pg)] = data
                        except Exception:
                            results[j] = None
            except Exception:
                for j in jobs:
                    try:
                        qi, pg, data = fetch(j)
                        results[(qi, pg)] = data
                    except Exception:
                        results[j] = None
        got_any = False
        for qi in range(len(st["queries"])):
            for pg in sorted(p for (i, p) in results if i == qi):
                data = results.get((qi, pg))
                if data is None:
                    n = st["fails"].get((qi, pg), 0) + 1
                    st["fails"][(qi, pg)] = n
                    if n < 3:
                        st["retry"][qi].append(pg)
                    elif not any(not d for d in st["done"]):
                        pass
                    continue
                got_any = True
                self._cat_ingest(st, qi, pg, data)
            if st["done"][qi]:
                st["retry"][qi] = [p for p in st["retry"][qi]
                                    if p < st["next"][qi]]
        return got_any

    def _cat_exhausted(self, st):
        return all(st["done"][i] and not st["retry"][i]
                   for i in range(len(st["queries"])))

    def _cat_pick(self, tid, ext):
        """选一家接口：能服务端筛选的优先（页页是满的），不支持筛选的
        先到也等它 2 秒，实在没有才用它（靠多扫页攒满）。
        探活只取第一条查询的前几页，选定后才由 _cat_fill 批量扫。"""
        def task(prov):
            def run():
                st = self._cat_new_state(prov, tid, ext)
                if prov["filter"]:
                    data = self._fetch(prov, self._cat_params(st, 0, 1))
                    self._cat_ingest(st, 0, 1, data)
                    st["next"][0] = 2
                else:
                    # 不支持筛选的家：各条查询前 8 页并行探，稀疏分类
                    # （如港台）只探一条查询可能一部都滤不出来
                    jobs = [(qi, pg) for qi in range(len(st["queries"]))
                            for pg in range(1, 9)]

                    def probe(job):
                        qi, pg = job
                        return qi, pg, self._fetch(
                            prov, self._cat_params(st, qi, pg))

                    results = {}
                    try:
                        from concurrent.futures import ThreadPoolExecutor
                        with ThreadPoolExecutor(max_workers=8) as ex:
                            futs = {ex.submit(probe, j): j for j in jobs}
                            for f, j in futs.items():
                                try:
                                    qi, pg, data = f.result()
                                    results[(qi, pg)] = data
                                except Exception:
                                    results[j] = None
                    except Exception:
                        pass
                    for qi in range(len(st["queries"])):
                        st["next"][qi] = 9
                        for pg in range(1, 9):
                            data = results.get((qi, pg))
                            if data is None:
                                st["retry"][qi].append(pg)
                            else:
                                self._cat_ingest(st, qi, pg, data)
                return st if st["items"] else None
            return run

        # 只锁定能服务端筛选的家：不支持筛选的家本地过滤后一页只剩几部，
        # 在佬网络上出现过60+2=62部就到底；那种情况不如走快照全表分页，
        # 详情/播放仍会去各家匹配，不受影响。
        provs = [p for p in self._providers() if p["filter"]]
        try:
            from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
        except Exception:
            for prov in provs:
                try:
                    st = task(prov)()
                except Exception:
                    st = None
                if st:
                    return st
            return None
        ex = ThreadPoolExecutor(max_workers=min(10, len(provs)))
        futs = {ex.submit(task(p)): p for p in provs}
        pending = set(futs)
        end = time.time() + 5
        try:
            while pending and time.time() < end:
                done, pending = wait(pending, timeout=max(0.1, end - time.time()),
                                     return_when=FIRST_COMPLETED)
                if not done:
                    break
                for f in done:
                    try:
                        st = f.result()
                    except Exception:
                        st = None
                    if st:
                        return st
        finally:
            try:
                ex.shutdown(wait=False, cancel_futures=True)
            except TypeError:
                ex.shutdown(wait=False)
        return None

    def _cat_fill(self, st, need, deadline_s=8):
        end = time.time() + deadline_s
        while len(st["items"]) < need and not self._cat_exhausted(st) \
                and time.time() < end:
            before = len(st["items"])
            self._cat_round(st)
            if len(st["items"]) == before and self._cat_exhausted(st):
                break

    def categoryContent(self, tid, pg, filter=False, extend=None):
        pg = max(1, int(pg))
        ext = self._extend(extend)
        if tid != "remen":
            # 题材类走内嵌片单（每类420部）：接口题材标签是空的、靠关键词
            # 扫页攒60部要扫几十页又慢又稀疏，快照秒开且筛选本地真筛；
            # 点详情仍去各家实时匹配播放线路。热门类走接口实时数据。
            return self._page_slice(self._snap_list(tid, ext), pg)
        cache = getattr(self, "_cat_cache", None)
        if cache is None:
            cache = self._cat_cache = {}
        key = (tid, tuple(sorted((k, str(v)) for k, v in ext.items() if v)))
        st = cache.get(key)
        if isinstance(st, dict) and pg == 1 and time.time() - st["ts"] > 600:
            st = None
        if st == "snap":
            return self._page_slice(self._snap_list(tid, ext), pg)
        if st is None:
            st = self._cat_pick(tid, ext)
            if st is not None:
                cache[key] = st
        if st is None:
            # 接口全挡/只有稀疏家通：静态快照分页返回，下滑能翻到全部
            cache[key] = "snap"
            return self._page_slice(self._snap_list(tid, ext), pg)
        starts = st.setdefault("starts", [0])
        if pg - 1 < len(starts):
            start = starts[pg - 1]
        elif starts:
            start = starts[-1]
        else:
            start = 0
        self._cat_fill(st, start + self.PAGE_SIZE)
        items = st["items"]
        if start > len(items):
            start = len(items)
        end = min(len(items), start + self.PAGE_SIZE)
        page_items = items[start:end]
        while len(starts) <= pg:
            starts.append(end)
        starts[pg] = end
        has_more = end < len(items) or not self._cat_exhausted(st)
        if not has_more and not ext:
            # 接口扫到底却明显少于快照（稀疏/半挡）：切快照全表，别62部到底
            snap_items = self._snap_list(tid, ext)
            if len(items) < len(snap_items) * 0.8:
                cache[key] = "snap"
                return self._page_slice(snap_items, pg)
        if not page_items and has_more:
            # 这页接口取失败攒不出新条目：回快照同页顶上，空页会让壳子
            # 判定到底（pageCountOf 空页收尾），不能回空页
            snap_page = self._page_slice(self._snap_list(tid, ext), pg)
            if snap_page["list"]:
                snap_page["pagecount"] = max(snap_page["pagecount"], pg + 1)
                return snap_page
        pagecount = pg + 1 if (has_more and page_items) else pg
        return {"list": page_items, "page": pg, "pagecount": pagecount,
                "limit": self.PAGE_SIZE,
                "total": len(items) if not has_more else pagecount * self.PAGE_SIZE}

    def searchContent(self, key, quick=False, pg="1"):
        pg = max(1, int(pg))

        def task(prov):
            def run():
                data = self._fetch(prov, {"wd": key, "pg": pg})
                raw = [v for v in data.get("list", []) if not self._is_junk(v)]
                shorts = [v for v in raw
                          if "短剧" in (v.get("type_name") or "")
                          or "漫剧" in (v.get("vod_name") or "")]
                if shorts:
                    raw = shorts
                if not raw:
                    return None

                def rank(v):
                    name = v.get("vod_name", "")
                    if name == key:
                        return 0
                    if name.startswith(key):
                        return 1
                    if key in name:
                        return 2
                    if key in (v.get("vod_actor") or ""):
                        return 3
                    return 4

                raw.sort(key=rank)
                items = self._dedup([self._vod(prov, v) for v in raw])
                return {"list": items, "page": pg,
                        "pagecount": int(data.get("pagecount", 1) or 1),
                        "limit": len(items),
                        "total": int(data.get("total", len(items)) or len(items))}
            return run

        result = self._race([task(p) for p in self._providers()])
        if result:
            return result
        # 快照里搜
        items = []
        for tid, _n in self.CATS:
            for e in self._snapshot().get(tid, []):
                if key in e[0] or key in e[3]:
                    items.append(self._snap_vod(tid, e))
        items = self._dedup(items)
        return {"list": items, "page": 1, "pagecount": 1,
                "limit": len(items) or 20, "total": len(items)}

    # ---------- 详情：多家线路 + B站线 ----------
    def _norm_title(self, name):
        s = re.sub(r"[（(][^）)]*[）)]", "", name or "")
        s = re.sub(r"\s+", "", s).replace("漫剧", "")
        s = re.sub(r"第1季|第一季", "1", s)
        s = re.sub(r"第2季|第二季", "2", s)
        s = re.sub(r"第3季|第三季", "3", s)
        s = re.sub(r"(国语版|粤语版|国语|粤语|普通话版|HD|高清|中字)+$", "", s.strip())
        return s.strip()

    def _play_lines(self, v):
        urls = (v.get("vod_play_url") or "").split("$$$")
        out = []
        for u in urls:
            if not u:
                continue
            first = u.split("#")[0].split("$")[-1]
            if ".m3u8" in first or ".mp4" in first:
                out.append(u)
        return out

    def _ep_count(self, v):
        urls = (v.get("vod_play_url") or "").split("$$$")
        return max([u.count("#") + 1 for u in urls if u] or [0])

    def _match_in(self, vod, prov):
        base = self._norm_title(vod.get("vod_name", ""))
        if not base:
            return []
        wd = re.sub(r"\d+$", "", base) or base
        try:
            data = self._fetch(prov, {"wd": wd, "pg": 1})
        except Exception:
            return []
        orig_eps = self._ep_count(vod)
        best, best_score = None, 0
        for v in data.get("list", []):
            if self._is_junk(v):
                continue
            if orig_eps >= 5 and self._ep_count(v) < orig_eps // 2:
                continue
            score = 0
            other = self._norm_title(v.get("vod_name", ""))
            if other == base:
                score += 4
            if "短剧" in (v.get("type_name") or "") or "漫剧" in (v.get("vod_name") or ""):
                score += 2
            elif base in other or other in base:
                score += 2
            if str(v.get("vod_year") or "") == str(vod.get("vod_year") or "") and vod.get("vod_year"):
                score += 2
            actors = [a for a in re.split(r"[,/、\s]+", vod.get("vod_actor") or "") if a]
            if actors and any(a in (v.get("vod_actor") or "") for a in actors[:3]):
                score += 2
            if score > best_score:
                best, best_score = v, score
        if best is None or best_score < 5:
            return []
        return self._play_lines(best)

    # ---------- B站线 ----------
    def _bili_headers(self):
        return {"User-Agent": self.UA_PC, "Referer": "https://www.bilibili.com/"}

    def _bili_get(self, url, params=None):
        if requests is not None and not getattr(self, "_bili_cookie", None):
            try:
                r0 = requests.get("https://www.bilibili.com/",
                                  headers=self._bili_headers(), timeout=3)
                buvid = r0.cookies.get("buvid3")
                if buvid:
                    self._bili_cookie = "buvid3=" + buvid
            except Exception:
                pass
        headers = self._bili_headers()
        cookie = getattr(self, "_bili_cookie", None)
        if cookie:
            headers["Cookie"] = cookie
        last = None
        for attempt in range(2):
            try:
                if requests is not None:
                    r = requests.get(url, params=params, headers=headers, timeout=3)
                    data = r.json()
                else:
                    qs = "&".join("%s=%s" % (k, quote(str(v)))
                                  for k, v in (params or {}).items())
                    data = json.loads(self._get_text(url + "?" + qs, headers, timeout=8))
                if data.get("code") == 0:
                    return data
                last = data
            except Exception as e:
                last = e
            time.sleep(0.25 * (attempt + 1))
        if isinstance(last, dict):
            return last
        raise last or Exception("B站接口失败")

    def _bili_duration(self, s):
        parts = [int(x) for x in re.findall(r"\d+", str(s or ""))]
        if len(parts) == 3:
            return parts[0] * 3600 + parts[1] * 60 + parts[2]
        if len(parts) == 2:
            return parts[0] * 60 + parts[1]
        return 0

    def _bili_line(self, vod):
        """B站搜正片：滤解说/片段，只要长视频；返回线路串或 ''。"""
        base = self._norm_title(vod.get("vod_name", ""))
        if not base:
            return ""
        series = self._ep_count(vod) >= 5
        core = re.sub(r"\d+$", "", base) or base
        keywords = [base + " 短剧全集", core + " 短剧"]
        junk = ("解说", "解读", "预告", "花絮", "盘点", "访谈", "插曲",
                "混剪", "吐槽", "切片", "reaction", "Reaction")
        best, best_score = None, 0
        for kw in keywords:
            try:
                data = self._bili_get(
                    "https://api.bilibili.com/x/web-interface/search/type",
                    {"search_type": "video", "keyword": kw.strip(), "page": 1,
                     "order": "click"})
            except Exception:
                continue
            if data.get("code") != 0:
                continue
            for v in (data.get("data") or {}).get("result") or []:
                title = re.sub(r"<[^>]+>", "", v.get("title", ""))
                if any(j in title for j in junk):
                    continue
                if core not in title.replace(" ", ""):
                    continue
                dur = self._bili_duration(v.get("duration"))
                if dur < 600:  # 短剧合集多在10分钟以上，太短当片段滤掉
                    continue
                score = dur // 600 + min(20, int(v.get("play") or 0) // 50000)
                if base in title.replace(" ", ""):
                    score += 10
                if score > best_score:
                    best, best_score = v, score
            if best:
                break
        if not best:
            return ""
        bvid = best.get("bvid")
        try:
            pages = (self._bili_get(
                "https://api.bilibili.com/x/player/pagelist",
                {"bvid": bvid}).get("data") or [])
        except Exception:
            pages = []
        if not pages:
            return ""
        if series and len(pages) >= 5:
            eps = []
            for i, p in enumerate(pages):
                name = (p.get("part") or "第%d集" % (i + 1)).replace("$", "").replace("#", "")[:30]
                eps.append("%s$bili:%s:%s" % (name or "第%d集" % (i + 1), bvid, p["cid"]))
            return "#".join(eps)
        return "B站正片$bili:%s:%s" % (bvid, pages[0]["cid"])

    def _bili_playurl(self, bvid, cid):
        data = self._bili_get("https://api.bilibili.com/x/player/playurl",
                              {"bvid": bvid, "cid": cid, "qn": 64, "fnval": 0})
        durl = (data.get("data") or {}).get("durl") or []
        if not durl:
            raise Exception("B站没有直链")
        return durl[0]["url"]

    def _parse_vid(self, vid):
        vid = str(vid)
        parts = vid.split("|")
        head = parts[0]
        title = unquote(parts[1]) if len(parts) > 1 else ""
        year = parts[2] if len(parts) > 2 else ""
        if ":" in head:
            key, oid = head.split(":", 1)
            return key, oid, title, year
        return None, head, title, year

    def detailContent(self, ids):
        if isinstance(ids, (list, tuple)):
            ids = ids[0] if ids else ""
        dc = getattr(self, "_detail_cache", None)
        if dc is None:
            dc = self._detail_cache = {}
        hit = dc.get(str(ids))
        if hit and time.time() - hit[0] < 600:
            return hit[1]
        key, oid, title, year = self._parse_vid(ids)
        vod, origin = None, None
        if key and key != "snap" and oid:
            prov = self._prov(key)
            if prov:
                try:
                    data = self._fetch(prov, {"ids": oid})
                    if data.get("list"):
                        vod, origin = data["list"][0], prov
                except Exception:
                    pass
        if vod is None and title:
            def task(prov):
                def run():
                    data = self._fetch(
                        prov, {"wd": re.sub(r"\d+$", "", self._norm_title(title)) or title,
                               "pg": 1})
                    for v in data.get("list", []):
                        if self._is_junk(v):
                            continue
                        if self._norm_title(v.get("vod_name", "")) == self._norm_title(title) \
                                and (not year or str(v.get("vod_year") or "") in (str(year), "", "0")):
                            return (prov, v)
                    return None
                return run

            found = self._race([task(p) for p in self._providers()
                                if p["key"] != key], deadline=5)
            if found:
                origin, vod = found
        if vod is None:
            # 接口全挡：用快照信息拼详情，播放靠 B站线/播放时再匹配
            entry = None
            for tid, _n in self.CATS:
                for e in self._snapshot().get(tid, []):
                    if e[0] == title and (not year or str(e[1]) == str(year)):
                        entry = (tid, e)
                        break
                if entry:
                    break
            if entry:
                item = self._snap_vod(entry[0], entry[1])
            else:
                item = {"vod_id": str(ids), "vod_name": title, "vod_pic": "",
                        "vod_remarks": "", "vod_year": year, "vod_area": "",
                        "vod_actor": "", "vod_director": "", "vod_content": "",
                        "type_name": ""}
            vod = {"vod_name": title, "vod_year": year,
                   "vod_actor": item.get("vod_actor", ""), "vod_play_url": ""}
            origin = None
        else:
            item = self._vod(origin, vod)

        # 多家匹配播放线路 + B站线，并行查，10 秒封顶
        jobs = []
        for pkey in self.PLAY_KEYS:
            prov = self._prov(pkey)
            if origin and pkey == origin["key"]:
                jobs.append((pkey, None))
            elif prov:
                jobs.append((pkey, prov))
        results = {}

        def run(job):
            pkey, prov = job
            if prov is None:
                return pkey, self._play_lines(vod)
            return pkey, self._match_in(vod, prov)

        try:
            from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
            ex = ThreadPoolExecutor(max_workers=9)
            fut_map = {ex.submit(run, job): job[0] for job in jobs}
            fut_map[ex.submit(lambda: ("bili", self._bili_line(vod)))] = "bili"
            # 先到先得：凑够线就走，不等最慢那家/B站（旧版固定等满7~10秒）
            pending = set(fut_map)
            start = time.time()
            while pending:
                got = sum(1 for v in results.values() if v)
                elapsed = time.time() - start
                if (got >= 4 and elapsed >= 1.2) or (got >= 3 and elapsed >= 2.0) or (got >= 2 and elapsed >= 2.8) \
                        or (got >= 1 and elapsed >= 4.5) or elapsed >= 7:
                    break
                done, pending = wait(pending, timeout=0.25,
                                     return_when=FIRST_COMPLETED)
                for f in done:
                    try:
                        pkey, lines = f.result()
                        results[pkey] = lines
                    except Exception:
                        pass
            try:
                ex.shutdown(wait=False, cancel_futures=True)
            except TypeError:
                ex.shutdown(wait=False)
        except Exception:
            for job in jobs:
                try:
                    pkey, lines = run(job)
                    results[pkey] = lines
                except Exception:
                    pass
            try:
                results["bili"] = self._bili_line(vod)
            except Exception:
                pass

        line_names, line_urls = [], []
        names = ["直链", "备用直链", "备用直链2", "备用直链3",
                 "备用直链4", "备用直链5", "备用直链6", "备用直链7"]
        for pkey in self.PLAY_KEYS:
            for u in results.get(pkey) or []:
                if u not in line_urls:
                    line_urls.append(u)
                    line_names.append(names[len(line_urls) - 1])
                break
        if results.get("bili"):
            line_urls.append(results["bili"])
            line_names.append("B站线")
        if line_urls and ".m3u8" in line_urls[0]:
            # 本地转发线：分片域名被污染时，手机本地 DoH+IP 直连取分片
            line_urls.append(line_urls[0])
            line_names.append("本地转发")
        if not line_urls:
            # 最后兜底：播放时再去 B站搜
            line_urls = ["正片$bili:search:%s" % quote(
                "%s|%s" % (vod.get("vod_name", ""), vod.get("vod_year", "")), safe="")]
            line_names = ["B站线"]
        item["vod_play_from"] = "$$$".join(line_names)
        item["vod_play_url"] = "$$$".join(line_urls)
        result = {"list": [item]}
        dc[str(ids)] = (time.time(), result)
        return result

    # ---------- 播放 ----------
    def _proxy_base(self):
        try:
            base = self.getProxyUrl()
            if base and "127.0.0.1" in base:
                return base  # 形如 http://127.0.0.1:端口?do=py
        except Exception:
            pass
        return "http://127.0.0.1:UndCover/proxy?do=py"

    def playerContent(self, flag, id, vipFlags=None):
        url = unquote(str(id))
        if url.startswith("bili:search:"):
            title_year = unquote(url[len("bili:search:"):]).split("|")
            vod = {"vod_name": title_year[0],
                   "vod_year": title_year[1] if len(title_year) > 1 else "",
                   "vod_actor": "", "vod_play_url": ""}
            line = self._bili_line(vod)
            if not line:
                raise Exception("B站没找到正片")
            url = line.split("#")[0].split("$")[-1]
        if url.startswith("bili:"):
            _t, bvid, cid = url.split(":", 2)
            play = self._bili_playurl(bvid, cid)
            header = json.dumps({"User-Agent": self.UA_PC,
                                 "Referer": "https://www.bilibili.com/video/" + bvid})
            return {"parse": 0, "playUrl": "", "url": play, "header": header}
        if flag == "本地转发" and ".m3u8" in url:
            proxy = "%s&type=m3u8&url=%s" % (self._proxy_base(), quote(url, safe=""))
            return {"parse": 0, "playUrl": "", "url": proxy,
                    "header": json.dumps({"User-Agent": self.UA})}
        parsed = urlparse(url)
        header = json.dumps({
            "User-Agent": self.UA,
            "Referer": "%s://%s/" % (parsed.scheme, parsed.netloc) if parsed.netloc else "",
        })
        if ".m3u8" in url or ".mp4" in url:
            return {"parse": 0, "playUrl": "", "url": url, "header": header}
        return {"parse": 1, "playUrl": "", "url": url, "header": header}

    # ---------- 本地代理：DoH+IP 直连取播放列表/分片 ----------
    def _fetch_any(self, url, headers=None, timeout=15):
        """取任意 URL 字节：域名直连失败则 DoH+IP+SNI。返回 (status, headers, bytes)。"""
        headers = headers or {"User-Agent": self.UA}
        parsed = urlparse(url)
        try:
            status, resp_headers, body = self._get_bytes(url, headers, timeout)
            if status in (200, 206):
                return status, resp_headers, body
            last = Exception("HTTP %s" % status)
        except Exception as e:
            last = e
        path_qs = parsed.path or "/"
        if parsed.query:
            path_qs += "?" + parsed.query
        status, resp_headers, body = self._https_ip_get(
            parsed.hostname, path_qs, headers, timeout=timeout)
        if status not in (200, 206):
            raise last or Exception("IP直连 HTTP %s" % status)
        return status, resp_headers, body

    def localProxy(self, param):
        if isinstance(param, str):
            try:
                param = json.loads(param)
            except Exception:
                param = {}
        param = param or {}
        url = unquote(str(param.get("url", "")))
        if not url:
            return [404, "text/plain", "no url"]
        base = self._proxy_base()
        if param.get("type") == "m3u8":
            status, _h, body = self._fetch_any(url)
            text = body.decode("utf-8", "ignore")
            out = []
            for line in text.splitlines():
                s = line.strip()
                if s and not s.startswith("#"):
                    out.append("%s&type=seg&url=%s" % (base, quote(urljoin(url, s), safe="")))
                elif "URI=\"" in s:
                    def repl(m):
                        return "URI=\"%s&type=seg&url=%s\"" % (
                            base, quote(urljoin(url, m.group(1)), safe=""))
                    out.append(re.sub(r'URI="([^"]+)"', repl, s))
                else:
                    out.append(line)
            return [200, "application/vnd.apple.mpegurl", "\n".join(out),
                    {"Access-Control-Allow-Origin": "*"}]
        # seg：分片/key/子列表
        headers = {"User-Agent": self.UA}
        rng = param.get("range") or param.get("Range") or ""
        if rng:
            headers["Range"] = str(rng)
        status, resp_headers, body = self._fetch_any(url, headers)
        if url.split("?")[0].endswith(".m3u8"):
            # 子列表也要改写
            text = body.decode("utf-8", "ignore")
            out = []
            for line in text.splitlines():
                s = line.strip()
                if s and not s.startswith("#"):
                    out.append("%s&type=seg&url=%s" % (base, quote(urljoin(url, s), safe="")))
                elif "URI=\"" in s:
                    out.append(re.sub(
                        r'URI="([^"]+)"',
                        lambda m: "URI=\"%s&type=seg&url=%s\"" % (
                            base, quote(urljoin(url, m.group(1)), safe="")), s))
                else:
                    out.append(line)
            return [200, "application/vnd.apple.mpegurl", "\n".join(out),
                    {"Access-Control-Allow-Origin": "*"}]
        ctype = "video/mp2t"
        if isinstance(resp_headers, dict):
            ctype = resp_headers.get("content-type") or ctype
        else:
            try:
                ctype = resp_headers.get("Content-Type") or ctype
            except Exception:
                pass
        out_headers = {"Access-Control-Allow-Origin": "*",
                       "Accept-Ranges": "bytes",
                       "Content-Length": str(len(body))}
        cr = None
        if isinstance(resp_headers, dict):
            cr = resp_headers.get("content-range")
        if cr:
            out_headers["Content-Range"] = cr
        return [status, ctype, body, out_headers]
