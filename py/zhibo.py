# -*- coding: utf-8 -*-
# 直播源 py 站源（央视/卫视/地方台/港台/体育/少儿/电影电视剧频道）
# 按佬的格式写的：Spider 类 + 同步入口，影视壳直接用。
# 频道表内嵌在文件里（2026-12-29 从公开 IPTV 列表 fanmingming/Guovin/
# iptv-org/best-fan 等合并筛选），关梯列表照样打开；每个频道备多条线路，
# 国内服务器的线排前面。交付前逐条实测过：只留播放列表和分片都真取到
# 数据的线，死线已剔除。
# 注意：直播线路会过期失效，这是直播源通病。某频道几条线都播不了，
# 就是线过期了，告诉小弟换线更新这一版即可。
# 节目单：后台线程拉 EPG（epg.112114.xyz），拉到就在备注显示当前节目，
# 拉不到只显示线路数，不卡列表。
import base64
import bz2
import json
import re
import threading
import time
import zlib
from datetime import datetime, timedelta, timezone
from urllib.parse import quote, unquote, urlparse

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

try:
    import requests
except Exception:
    requests = None

# 内嵌频道表：[[频道名, 分类, 台标, [线路地址...]], ...]
_CH_B85 = (
    "LRx4!F+o`-Q(5pGxU2vzs$czZ09z0L^1uK8{=fhK@PGgR|NsC0|BwI&;9x7w)C~X+N!P%>*P-{_pBQ`W+c6qi)q#59!A_2q&;S4c"
    ")`oz9I-N8JzBk9;PUQ@3S@w0rUO`5=J?51PpmnV@0)~pNq@Z*OE2f)L^f3^srD#ea34%{XnE(Sp3FH$a3F??lJw{X10j7tj00T`7"
    "ngc)p00TiNngAw(5Cq6b+L|<JJtwHqpa26vG5`PoGynhq00F6jWRhr_WHbQK00xZ)ngBG=0MGyc4Gj$d003wJ5^5wsnrPI-(?s;t"
    "#*-m7jY;iHWerU>iRvDp0qOyudV!&!(W5{B0B8Xek*T3iYM!R2=oIu%Q#BaUH>!Cf38U0B@}7ub5E=}JsA-J?dPafhj6sCZ(WBG~"
    "k|01$G$sUO$c(Av#)M21dYKwOQZxn-834f;N0Asn29HqQsL=gWN;>y|kN^<^Y3&=uB_oHaX%S3T-+j?ch<7{ztP(G$8`bSY;dQ+u"
    "k1oe8-=;wbgUsZHSW~O#?ld2Mhib094s89z_S-jC71Te$q~8B4E+NK~Ls!2VGsp4$YWlyo&sul~GLx~UD6N{+g8UB*ham(7L>CE?"
    "wUSE4jz*<y*Wr_`ko6d_iV;CUj8#!Z7{OIyf~<-$6h<E^r3{~-g){XTFeLO8Q7Wls1*#Skuk`#aLX@XGr_?iHjLg_kDKwy}D#!)O"
    "WXW!Vdp2CKaa4efGEzdCWKar188D@`pi?P}X)5mLT<K4+{_({>gOU(DU9P;ZnziU-#e%0pnV+sbFEiQpq^$?&-gK5#C;&~!qNs=}"
    "f(k_eU<(N%iV&Zg5_Jc06;%-xI%w{&TdFNkq*L{3rWl`2gU@)eN@=Dc^)B0M-b(ryy%?v%MGV`O_^@h1)i5=Lvgs=yCGBC721U{G"
    "c>NbLLp5QWEt2tD6DJu_ttH(B4SeRUDyov4n`O82U=kgK07Mib3|K`(g9SxJNT`CUq6o$)ixgNYFhy2HRZ&$15hPI(B1oecDHIV{"
    "D#cY*Q5Y(~MO2Eg6pIBGL_tC-EKxy&6e6reVkpKi07N1J#Q<a>BMBid5Y+?Xp8S);a9KPj&t}lp*l`*dY_=P&vA|~5>e}1{su+l{"
    "P!tvlF%cNDAd!L~sKHnuB1Isoj1f`aTtB6!I)Y`Yu(e#SRaQDEh+4z0$*Yyi!HlX3V<^H3u!@d~fEOnir^=PUgi6&ETf0Jq=$(Vw"
    "3*@usCk&XCc>#*iu?C3lr3W^Lgfk>Sbu-tq7)p|xaiq}^@$)L5LkOU-*u+$*N76>mwxAz>XW(tyqP5@lbvZ+qtEjF$wbsuRg<x2-"
    "F^$mem3gI1@MywWVwRa{UDG_FVHcE&jSJy5G0d#6(>SS?Sf%i2khCqKpu#ee=6nMwhB8RksLd55YA-)wl!n7x%^A~10fdq<HZs%}"
    "rH9{Q%1v`o8AxoZwhKc(8@~TfE&01Jk~;H88ilOI?DZv0MC9vbAj?Q*Q4|xl;;GZP*=^fkHgXUFgb}QWgdI~rgVzdougBTQRHKVo"
    "T*ZdA##`9pB(4v9$AU>6nm}fkTW1Vq_%flgx+wDio87t{z3vq1PPS!L6%EdEFr9uoow-j-^}Rk?5KJ}2R`)ykU+hszPQjt>G*e}2"
    "4vfblRYMSS$9SwBhgqdhJ4#*u63OKKeBIm2e^!^<Mr^#+udCD5wCYE*#!`IOdi6f8dF}L!sE~ErMM<v_lLBE~`je!TCmDlkqn}pd"
    "J8JV@&qQ@t{(d&DW2?08(hDlOFGt{4->0qG?>VagJy8G-uU^KBc&L|ART4W<x+O@^L}HnsO)q;`U2=Nl4PYe$4|&sVP^C%f3}V3v"
    "W_Gr^tIFU`80A{_H%EcAo`FtQ8RM@DB)z;%^3}b*8~=-L$L@T(F8trG>iyR2)@yV-U4kDQKOH84_!;rAvsQ-uM==}gGu5T+eEKr{"
    "vAHlJ5qyOuSiI$_o$9~xY~^|!io{%c{;W6;I{4tMFUs@$b2S!Q=Y!L++K!i)CKV5h<@M^41&S({sSxjX^9EbInFc&&&0MtrC7x!("
    ">TfEl)>AbADKCIPaClk!<v0Z4NJ{x=Af%NaRs>q$OYlnUkmah7Ez@&{zAtA>dpWo?Sqn-lUAv7j6Acstz?}h!g6SFnqYeT&fSDK*"
    "AiBGecku1t;dnlsWE*1B8AU~hZ!RmeGG<H`ilUIEQ5Gng_j7KUaD^G=$OQYd@3*R|ufQcLs;a80s;d0ee}!)QH&;ObCFJ<3j$Z~g"
    "1WgHaiUp3t+%c;>S!(G1Xk#S7NlK|GqsAt!B1os1ohr2UO`0@^0kfkR-p&&snm9AWz;o0wV95lhBOIR}dsci#P<l<DqSDMICk1gE"
    "Fl4b1QFf(MPsn6MXh+M-oBWh}g&eJT^YHnzhLE1POdbm1UVdw!brMDpSt2-V>}<WK8g8j3NjM}Vn#6=jsn)`WXb$wfdBXcH6R;bu"
    "Lfa@fGu1}GneXWpRYX{-iEy2-lNV6P1iqHqg1}5&Bn<X6Youu59J9>x^eFF!__{0I#dgdGDmPB1J(#v4n8{7vo4inOA(2p2Le{ao"
    "PPe`O_YaQhedLm;h%j8r40WOkh=T~B3~sJYVHHG3h$96QQ9%(zK}Cuz1&E5VMHq_(kyKD(qzcFht%hoZ6ht(bzKH?-V^2<ddMjC^"
    ")g%pREjWG)U4<TG%}AsXReN;`R8fo;D5Q%Zj1h_vSjeOzfU%4eiYyj24o~kSNjvY=-TiZqN1w-Cr7T-2Fevm$RmdKRCs1;mnMDfV"
    "h$yHMjRa>tHTlqZ4_KCr#p9h-B2-}>ZyoGJ&Y5JYr8zSS9HmWRokJUFC}W`8fFX!u6)lGud>LxWbLSaJBiOd8nUI;#yKcrUwv$Rl"
    "=2#0N%povXY`9L#0|3d@Q!zFf$_7+bS2-LxIsh;|@uRb>$I28Q8hme^5P<o__`1ca<ml&0@t-G5!ahSYrYbZe00*Uba4Oysw&W1@"
    "h(eFEtoOGjO~-{alTBt>X>rzB#B#PBAxo2pfmi7ia0otZ=0XJvw-9#BGa}i_@1gP+=Dys39V#g`9M*QQ*GIOwe}?uW%b3%%PNx|e"
    "?W>r4ruS&neW+%#Aq8s8F2<^;BC4XOs6=8b7Azn=9e-DTx3+5C*_R+rTp0}H^|uw_U_{2F=!k{U*)ju)m^uf61PM3gdd{?oH0;^p"
    "*W$|MM+s!HF0#uioi!;lG3pvl2YxzE&smU>GU58q#FpchO`RPvhlD<Lvb>Tldpl_5rW0*YSn{TQ)(+Y)jW@hJc;Ah2)0fw(|Etw|"
    "q&AfkOUp(!FfC-iZI&laE5=^)Ez<Ht+mA6udZIcPT6@-7Qv`)`)VlPMZ7IA|-QNgca->l2aTLoMFq(Q|hA`mdp~9QpAi-xiF7v^Y"
    "W&<pmD5|^aYDNCkSY8zgUC%@axf1VjM?9m_Hc520&<>QCR{CIK8)!>HsqpQhvOMM7$0K-f^l`3pfmKDj@M?>h&_&_Hh`BXb`U_cC"
    "IBh)^DJU=vs;2af0!{_d3zlF?`Z~5E#S*DHY7;E1j?I@g`Ip@_`TR7%J(bZ{E1e~q)K~9keE!kR-rVxtC&zv7Xhz*ttrpaScIjA4"
    "rf1iqr2UB-?)`duc|G|6Up_G8%&OpUh!*IbqrfM4AVPumqm)B6nB4<2wfvs8`(#>8T88Bq(XLfxGRe!n`3J0=A`gHMa4!k&vxAtf"
    "^h-`Vnkj?5V(~!`9OUTgH-smw=w@yWmW86^v%Uz%S~)bkklE<usjryiL<YuHTz4uLSY=Wg;e>#wfzZ^F6?n#+^M_If%~_P<u?|5w"
    "7-WTRxk>V^=d>4T>@6YzmNO}!$hp{(ajh++)Y);s@;9?2+LXg3Uq(UHcG^;!k{FtW2B?`-6Hj(8<+Q#3Yj3}fH+@sQ=551`?=j8C"
    "i!}1;98t(#IWTYgJhhFb78-BUsOmOi@ym(8wNFKT4PRBiEJf$0Lrf$zj3J6c7Vivx9v-W;np2XzzE5>l8}p7ldu^;B`nt*;-J0ew"
    "q^8NsW%T{5`aiczH8U-K1T?Ms`{drV4@9eK1iAch>a<fka#l*_?|gW?nc<EUqzAe!rMyVaDX@qP8(GdN&;db*E$~M*lv2>Op$7<+"
    "a21r<D|=8>4|m%3`}_TMO;(O~MQW?9m-6Q9^><RIPE?y-ol%sg{%*mc+bB*7<{>Vs_BXg9AR>IOTxxCFC#^NgrshpY1zv#wcmvQv"
    "9}}Bc^Pv@#amT(8N>k7a096kq4ywuu>alG5&DHDxss!b|r24og-H{M6-_@IVFNBaQPYXX)p?5nLF8t$?ATGqVjE-9PK7p&a^dbNn"
    "3=2Zr=?nl~@PN~PWCPGQh<z1y&DVLNUt7)<#mS}_Y}_X$3koWVDvoff<IBI(>eh9b=PC~OH957-IvF#>ym^(rmeKL&Zj)s!^t+{k"
    "<1Q%pQLPi0)YGM<aV6>ZzJ|upr>qe~RC($k;=Hr4o+%nsk`2NjOg*6vAx^(TUrMjRG-)cX5twj-3fRY(2z9+Xx~UztGLjoMjG+i$"
    "anlkZC{7d>(?kb)dml3O?s7oGunU8}WUV7k{sw#rT1__@2`V=9qe>!`Txqqd9bU$FK}ESo>%O8H+4{`h0oETc-s2f0isv|YH}XUP"
    "EyT2h$RwSODZ@3Z&5K4K1|J)ADK2I4l1)mI<D?}{?Y?1yq2MF<ojK!FWJG!>0NO|jn>=#x=!$oq<Dy-}`&^t(thc<O&zWhRdlImg"
    "9_Xt*@wLg$uXfE^Rvig-NT`AFZ5(Gd0ES?4QaKY?Bexv!+oAv))nNS*5e6x=F(V8}FFI*@#9PdqWnE!u#fa=-k{XKQ)}f>ByX254"
    "IWHiJ6HnKHS^~In1#scaPW7APD909~htO<O2ARZNvP6s$n!hrvSkHr7-u64S=IN$`;46$4O%q7rdmNCYx_J`gh;+otv+FW1W(t61"
    "&DIEkvzjxz`ZX~9W%{zLH_lGo4C?qt4k>!l_n5ESYjv@((u3Xwu5Y}jB6x{AGMQ5MHpUA&Isj22i|9Q_TFcP4WPxU{B(mI!rnS27"
    "ed#(iwZL=txVcXv%A043=+Vo&)QzF0yE?Jy7U|q~pduS8AR{OV9?71pn>bXG;-?9HCng0EQl2Bwz&YY65SjxoXz9D1UjUKfB3)8d"
    "c-7|Q813Vm2o`$dY|-Y8TV1Wsq#v~J-f3CfOtpHQtuIJg!3)-!vYLZhzpN&cL?S2w6E2)Lx_Qf%l#*?>U^&}OU(3TVh7!OU?+#I1"
    "WO_q9=H-_=!RY=^tfLDea7=9nim9X;=#U9Hr>E$_!Mkl+F6?Tym^pf4Fx7QlGq)WG#k$(9nOhtNq^RlKahuJJM@qJmcutejbh&IF"
    "Kf76?>v}Np;HVBmP@sbdDbyhG2lDUCp*gmrz~;$RK<pCTJD`XllBI`Kp$f-}KcdH(E#xUN4esD+nnkrYXo68?EcI5-?vS3Bo0Xp1"
    "!f~ZBX3q8RN08psKurRJp3QD<<h#nrgh9d<&Qgei2~u?=ac329hEkVKe;eDLMP7K?k9zi5qjzc3j*sVixS@)4jL&xM(zMQcV{e%n"
    "s%zVPTQ+a?{u$|d)$W8LHjEZ5ilD561QB3_L1d6oU@TQdAVDIF20=)~1r-JiWMqPY7(`TLLI69?ZJfutZ^$z9ZX}#ci{d*HY2xGz"
    "?rHHEhOo@%8k&P^Sz#PoG#Sduu+`;O@ZiCUR*W@@a;nA!%BvNNQ#=$cxz)MjJW^FvRjuS&FAl(|pQ}6sl1}3YFakbM4b~8zJQW1O"
    "#I+d_6werhAX#ik1TTxk_C3pPwPj{l&PgWkt@M3K-_t;w4IRN4eIV8-F--lqucRUb9K!SsNT`I<bBCQdlMl(TVlpC$5-|}Tz!6pQ"
    "{UQK&e7?<pso_DhSye~dT`%^(Rg`iwca3f$35;nZ0yL3J1@`TQ^r<!TZ>GL-4{jh!W=m}=_}DRHeT2!77}Fq#hbKpe-uqfVA+E{G"
    "skdW@j7<5t4~;cDmoD#D8n4GU@bHk@+5wl6HW3pFag;y-+0)Qidk*e>?QwK-T;R}IEE4Lap4fNyc`w0x%YRvytG^D0<HuFzfL#Ea"
    "9Zr)qmfQ094ul<>J<ktTLtd_fnCHCuoT{3tpiR_lvjv_->h&4zGZoqQT%sTh_vCp@sfM)tx=90soag|G$$D!ZF9>LJpuHQ1ybs$W"
    "0SvFvp0e1zhywk|xPUVil<zZPJXYAkn8X0>R;;@?5ZMlclUmOK7m{JG?<AZ&=&Fc;mGOus1w=d(@~Z8x1k7Z1kg2{Y;8nNASu=_$"
    "a5d-vc&P+Kz@+Mcmvk{Z+ok|-G&I9*eb}1vyO;tVoC>!huat|e`Cvo|)Ih&05JZyqY}herdwXmB&KWKExgg_}bXb>Mo`^3f?@_zu"
    "SmxyG(QQB#(wZcFto8kb0atYMvOHEuD(!$(h_82(jegW@B~9!fI%Z+$6;2$94H?Zu7(qCLH9AUXB@9s0Byj4lIv{wQphX<cAwn`a"
    "yiN^?f&@jQ%rv1|h;0gKH)a!RD4{b>4uKHa9OAKDTx8bXQj~>`Hta=~Yfo+mVj>OV^lN(tpstU{sU5W`xzBMB0CEW#aGvwfGtzkY"
    "Tc1bo!d|}8LV7+9`;oUlq++^ea@n4?!>cITdKL7(*QYr?#BXn}<2-4kWLkT}XhqGTOc(l}e@{6=yJhv?1bT;84`?3<k<P{TtJAN@"
    "KDHO^y!$H<=*A~<2VHOWeqtp%q~Y#*^vQbFj-8!EoA;<j$`2VM>^(6ge8tzg>Z+wfEeA{?0}~igGHD7!DkYISQhM=(#W6F0xQP22"
    "VAM$%TSloaFD6?x_H#H$=liZMcd-4b2v=P14l*Dns<*D-$d@q}aUhC{Di^P%XzIwdswFRGW_YG$R!LdC>5JXwnlTlQlOp@pn7LZv"
    "tUQZAbe&dKyjobMn3R0q&)LtzYH@eZzo#ebyoYi2@ZXi>NL~Y+k7)rGFxQe<Du%R=tkr<DE_qmNc-@h~qhWVdsJHNCWXSX(YL@fl"
    "rQPDa+;_>)@a)GgG1c#$K4fq1K3Yh2hO*Uk>1<M}r<TS1*6l6s{T#kr7k?`GzSg0M(|BCBx#P2Q=e9KROF}wPxPH4h;x9Gcr-)HI"
    "`;i^j#`CjMe#Ar|3CDJ5O(Az#E$I=rw?Ywz8}@y4jz?b{^vI`}a1R6o8hF)%#dHks;W~Otm?S5*kdjv3sPg5>$s}Oq)Oh)B+LA{`"
    "Ih6LT6>B=LWcX^<wVasUc~q_Tm%OdM$s*p?d*@OG<{7&27!-^|8tbCsa0XG(Z)U@pCRRN@SaQV<toSFYsfqMimQ~E1r7q_TKGGc`"
    "B%<Rnoi^OQ*t}l5V<wtjH}oPPAo>;SXY{q=qMY|(vv7WD>0E~{^e%*CH)rE)7i2Fo>oZF9gpsA&gG1fe-4ONyBeT5dV`h2hX`RXC"
    "@m>Laubv_vtqcrWHIVg%YOlHSea@IoT|S4im9x|LgD1fBaqsK4KJ<yuqza=^L$Z##f?cLaKthO?;Z?w(Q3(nf=fdJ-V$aAFhlxlI"
    "-zKir+qvhao}!iWDFtV{Utv6AZ@wld`RjSP_^V<Tz2SK1X=6!M{}Ly5$RL63p$@~LNGFAISgvr*J-Og)TR=qZ@xMjt%1$c>7t(30"
    "m!P|Ec@VX^4T}gTmxeiOGALlar>{T_j%R<4oXs?1u-Q61&kr`1!)0`I#6BlA!^R|>Bvgo;tn*-%I~kQIwJ*6bk*Bgo5<Oy`re@4)"
    "_;GqLEgJ*E<6$Segd#dPaJD|KheLKAj_$TM$0vu6Z=8Ce;6Rg3cPp6H$fep@DHW>tX|=8{wuH1brHgMioZD$gbZfR8{p<3$;g3^m"
    "@sL3S<RAgDZF+o+p83^@NnNY6w^U;8dpi}4#p`~?={}FX0GFrZq-GwJh;nthQ$KSq9<`&gcceq!s3e|Bhz||OR&FF79I6w%ousG7"
    "nNW58zy_J+B;q}PFOMdN+t;b`PJldyzE>>S5{5`rgaqFtkoazn<tmVyx-CS_#z1Mwi417QPpt3n-`b<bufEfxe}?~~WL{2;RZ^5%"
    "5`;xV$0vi)OL*~do1~NF*EPl5g^)U<hanKl1-v|0+>tQZ<FPUF^r9sFnn<dZP*ntp-s<5x<l5%py}onrWxbGLmMmwxx=M;bixCt="
    "<RqLjj08#B#=i0047BwDtLtg>UZ^?ul0~Vh<x-SgR+9d$(rMz^ByJ)dyFF9YLE|HQL^_qkb3V%_87B!OhR;lN>nG8zk3`cVP8|Cn"
    "Iumx2dN6<l_ZkR>dE9vv*wsY6P)!p&Q3Mb?<ZTY<hUkO6QYl@`I_n7|l46LE&qqRJSiif;r_)n_AmE1QlJ!;<vy=+7BM?+Xf-drE"
    "zG_#I5WdDDtQT(xKNVvAWXWPC_5f+=6F(?)W0<ei;h_?o2L4ITeBBPP_m8&%ecF(kZ_q2*uh1S_{(ZdCK6Fo8Y6cSpB&y-?*%4On"
    "o42zhi|QcFT&+}<P~96#81(A}YPo$7umR#DOyZEw6JUTRF_UBfvF|dF768T_mO>EZW6>llF(lOpfq-T*D40T3NY@bxXHqci3tmXB"
    "*E&v=Ps9_OpV~A%bxRfsDHnm1G73dd1XdC%!XgnBf{PXkbx&GA4r916N+j4x6(QrS-?yN){U^}om)pe>r+FPGKz5S=#RM3_NGM6-"
    "7%Lb_7L6hjb<zno6uLLi#!p|x>Vx9GS7G#94NWP1=DT>t%gzxpbg{yT%cwJ*PptuhNPHS<4}0a`B6*`em&twm8kk58@<+-il-p~~"
    "%ShXF3Q{E#RYk&}o!mx<VUoi_3jHdEcqgfzze}T+dAoMa#MK#5C7EO*F7p|c!ri&VL&79UlxkFf7YbmpVW}evB!Ru8OC*%xNnt`>"
    "DQS5yS1qubSS>av#qP8QF*ee|B9?r2(++7DotrgnU`ZOTp3vH%)tt-ST#<OQW|vg!cGc-i%Sj^CM5>ilQWG4isx|M~_~G{bvPQtu"
    "L6ivj<5uJ(omkD*+{m_WetB*>y3mI_lbG6SJ_yo4!kYDL^KXgrM3HDAY36Q{07=yil=7_az`$WKf^yBw_K^r>hTha;P|h$$Dk1U2"
    "LY><7#ECvE84^fh*AWepF*VH+96_>b$j1b85;Mh%!HVVS>2?6fZ3%Ab-{tui+H%zJy~LS4>5F7}<e$moAUz@Gh=g}wyy2Eu=<nzN"
    "m%TDiQG(oUp;1vsTSOQoh6y|MZ}nvfZmR^HMjX0!81lxfF(i=tTb?=RBfUu<5L$BcJ=;<t=f%L~)g*dce(1DklB5IxRx0-mlyPa5"
    "rc86=J+yb8*2%?zfzu>+xZ>o1*H)?2*3qk*CD474;oWWQCVPuK9CdJ)k}Hz9khiYEixn*sJ9jAAkak=$Pclu5=@SOtcQlL>b>w2@"
    "(J`VS<ML#~GDz6nN!Xm&>4sP#4x&Ll`=yB_GTbEoQ!bC26o`AhLJ~P$Q4sB(XTQJEO$sM<NT-`LP8e8S&DXylMTFw2w+3@o{rNLU"
    "cQfX0{93kJ<c#ft1-!VmE<n#O2<wihh;!PqJs*3Pa*CA0)oHy}x$}g9CIjL3pHq)X4L$KSOF7;E*B~9IrJET>OHDno*?-2u&jgvL"
    "T}y>Wlhe`cSe$zLy!Fk<=0t|~8M;qvV|+;=^4dUJa#WF>5Mio9LHN`QrvoW0K)jLDZcltYJjcOjPiu!YEKvjN-OD3aB<}dD!PkK5"
    "ncaD@(POp5f(FvsUGRWDn?X#+C@e-KX|q$dNEjgu<kP!36Mj+G@coYf?+-8M`O)FCUisT@pIu&FTbbo5PIkD6WA9@iIAe2X%{aDm"
    ")p@#|Jx^J(XFE8~L^`<9IxFq`++h*!v%%@%ey!1?kr16iqy(PoC8@HQ+*Cjz1teX_L=s0GzlwDCaCM&^j5nr{wd7?jEWUD<ljgRd"
    "WHC!<1B-3@_viq2?4$3x5@ZDE%Kn6Y{tKE$>(r#^l21yyk1p1?bAlG-ia7Xk;x&DF?j*8uk`N0CUc{?55h4J&_8tRJc_(}zgGkUI"
    "p#K{a|H@hXDF2yHz@s7jV<kx}{a5Lhv_ut?0MIBpgoq$CO%qWL_+T|aP$*gb4I+Oz{hDYAQuBgG-69DneMe-&q>F=4IAt+1HaJL<"
    "bH*j#xtcHh52(jv`l~gqsQf>>vB}bEPR?qk@v=|-@;FH*FT;AT-BC{Unlgg{3Zd0MGO?p#Kz2gzB+WINFY#wzD3l+_*-BDB+mSHm"
    "hSrivCiCBB#l2;o&*AoZs?}<}?GB{pV+$@RSiZ4#E=1hi^ZMJ3u<K-CWT*U5#FA`$D!;C!vt(={mwXJLz|}H{7IVcW<)pHuAL^Jl"
    "MH=BrNeT3^g*|Gul}l39R7{%NnWHiExfDJKyiJ8NWLdpD$EE9QM~q&or3?jGBRZmNf#o%tYrvh+OB0?Z(}ad~2FJ(p7)%L$ax3Lp"
    "S^rg+V>FRcPpR6$Wa^@@OF`#Ss#Qn2ooUq789p`&1qno8p4ZauWb@>2dM4&AhdK4%`h8LCF*zB|sMe@ndsE!=z4kGRoI>WtPp<20"
    "XolI`@p3yHufz1Y5))L81GRwO`LIkMO13)Kod?->F4@f_g(uXXY8lE<|GUtSvAF3xB<TwRa={NY;|~sK<Vvp(R&gzbAhekpw2J|O"
    "M_+vFA34%+b^^fGZ7O<ZtR+^MBqcI@ifxi6(wl;d_CNTP@?B**7Dj`=+3Zo*OI7M?L(YB77~)^;|GMY{a*0r~cg&80%0~r<&N(o="
    "kkUp_n|Z65fwaXDWkkAfoo_;<VrF)_4W^PbK?ud;Kk|tx=;s}|!n9#trC)RiL`5PgWl1HaDDrz4ut>s5N4b<AY3tahGr#1hWSSCq"
    "l@wCcwC6`l$<VX5qN<9DsF93R6(T1IoB<|)+!}&lNhVB^3SBWUDrzK?f6l9;6Gf3^UPi}pl1oLDJB?dnW?ZR5i7E|-F;lhwKvmLn"
    "h$<xr<7nX=W$|(tMGvj;728y+?eyKQKG5B<U-YWhUT4oe{a(d7bm}}}3N@;=7*mv>dF5PS)5b7!zX-_)Q5f!Egept3_}NKRXwa&w"
    "_Mm;ZcMiu&^6(pu6W$Kw50q`%s=fW)9EMp4_zA{+52NShrti*m8w|@44Q91oq^VX>*`#{g?sHt{pko-TWHXkzJYIyjmaA|#hc|z}"
    "XyA(j%`?)x)cHQIg*kRllUCc=8R@-tv*C>^zS+K++h?++pT2}}JW+D#&~^>K!ZDaF$Y@jav5D5JbizLmVjzf%60TEVSRC&_V-;8!"
    "Mz(XYFB~&tR^igTM7^X%Ur`Mua=NOon}qNi#vs@!KYqx@dPSm1Ee$vY1`rQCzBAo?;5mz($n0>rjAT*5cFUt96{F8X$Th0HCw8S)"
    "9!Zt$p2^B}$_f)<=drM}uyFAbd<VL5@v5q?cBxn4D6M2Fm3sSgamaWNaPt~;@t<uj_|BhHHJTWAVaV_rwKi9*QOp>|DwfKnRafQk"
    "V}FB>Zueglv}$JwXrcE-1!~dBERn-3FTlt)Vd=2!+{>m4a_HHPnefRh*!t;P(B_O}Fj;cfo+ruQih3oIyz|i8Pt$IQ=z|-r&D59+"
    "&)gpdw+SF9)~c%Y8e5#%8tO8KC_fH1GGmBR?R7$`jJkSitGs97>o!6e2z<ew*poerMxhI}UQnv&DwTVf9H-6v<JmMCKlsaR;{tYo"
    "&oxy=RaF&LRZnDV%2joE4Tdq>IA@qlVNq4y6-(}wUb%wpRaeLdgTbcTDBF(yI?uk>K<FT?q-jcVnAC?_<W@14#wD9PBN;&8_snBg"
    "u6K-KRaF&7pgK<<v!{J~nsoBjS21^5wL^y-9%Fq6yLy<cVX#ww&DU8?3Tj@J*~-dPzPA>-bhE~q)2mHG+Vj`0o%HMVuI7i**VyID"
    "BR5hTna0+MlPrs6Nz@JL86^zbv@JBTEz-n>7F)NA60euK2A?tr!8wfcU!UonMlh@9DwTOpLBby|%o*p6KF3Wrd1dXDNzd;5TUbEU"
    "gejP934#enhqZPo*d0)8l#Wi5sB2YwrX?EH$6aak41>?As_HlfwN+n1@LktzyX=)(&r2^SwO3c3c3G<!Rm`ef&oP--<<O`=*hB=E"
    "qu69|usssi@gy^FIm)_KFE-Nej4GFHI5wAsRkCQiU;h_!ML1B9@Ey3U"
)


class Spider(BaseSpider):
    UA = "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
    PAGE_SIZE = 60
    CATS = [
        ("yangshi", "央视"),
        ("weishi", "卫视"),
        ("difang", "地方台"),
        ("gangtai", "港台"),
        ("tiyu", "体育"),
        ("shaoer", "少儿"),
        ("yingju", "电影电视剧"),
    ]
    EPG_URL = "https://epg.112114.xyz/pp.xml"

    def init(self, extend=""):
        self._channels = None
        self._epg = {}
        self._epg_started = False
        return self

    def getName(self):
        return "直播源"

    def isVideoFormat(self, url):
        u = str(url)
        return ".m3u8" in u or ".mp4" in u

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return

    # ---------- 频道表 ----------
    def _all(self):
        if getattr(self, "_channels", None) is None:
            try:
                raw = bz2.decompress(base64.b85decode(_CH_B85))
                self._channels = json.loads(raw.decode("utf-8"))
            except Exception:
                self._channels = []
        return self._channels

    def _extend(self, extend):
        if isinstance(extend, str) and extend.strip():
            try:
                extend = json.loads(extend)
            except Exception:
                extend = {}
        return extend if isinstance(extend, dict) else {}

    def _filters(self):
        line_filter = [{"key": "line", "name": "线路",
                        "value": [{"n": "全部", "v": ""},
                                  {"n": "多线路", "v": "2"}]}]
        return {tid: line_filter for tid, _ in self.CATS}

    # ---------- 节目单（后台拉，不卡列表） ----------
    def _epg_key(self, name):
        return re.sub(r"[\s\-·]", "", str(name)).upper()

    def _start_epg(self):
        if getattr(self, "_epg_started", False):
            return
        self._epg_started = True
        try:
            threading.Thread(target=self._load_epg, daemon=True).start()
        except Exception:
            pass

    def _load_epg(self):
        try:
            if requests is not None:
                r = requests.get(self.EPG_URL,
                                 headers={"User-Agent": self.UA}, timeout=15)
                r.encoding = "utf-8"
                text = r.text
            else:
                import urllib.request
                req = urllib.request.Request(
                    self.EPG_URL, headers={"User-Agent": self.UA})
                text = urllib.request.urlopen(req, timeout=15).read().decode(
                    "utf-8", "ignore")
            now = datetime.now(timezone(timedelta(hours=8))).strftime(
                "%Y%m%d%H%M%S")
            pat = re.compile(
                r'<programme[^>]*start="(\d{14})[^"]*"[^>]*stop="(\d{14})'
                r'[^"]*"[^>]*channel="([^"]+)"[^>]*>\s*<title[^>]*>([^<]+)</title>')
            pat2 = re.compile(
                r'<programme[^>]*channel="([^"]+)"[^>]*start="(\d{14})'
                r'[^"]*"[^>]*stop="(\d{14})[^"]*"[^>]*>\s*<title[^>]*>([^<]+)</title>')
            epg = {}
            rows = pat.findall(text) + [(a, b, c, d) for c, a, b, d in pat2.findall(text)]
            for start, stop, chan, title in rows:
                if start <= now < stop:
                    epg[self._epg_key(chan)] = title.strip()
            if epg:
                self._epg = epg
        except Exception:
            pass

    def _now_playing(self, name):
        epg = getattr(self, "_epg", None) or {}
        if not epg:
            return ""
        key = self._epg_key(name)
        if key in epg:
            return epg[key]
        # CCTV-1 综合 -> CCTV1；湖南卫视 -> 湖南卫视
        short = re.sub(r"\s.*$", "", str(name))
        return epg.get(self._epg_key(short), "")

    # ---------- 列表 ----------
    def _vod(self, ch):
        name, cat, logo, urls = ch
        playing = self._now_playing(name)
        remarks = playing or ("%d条线路" % len(urls))
        pic = logo
        if pic and "@" not in pic:
            pic = pic + "@Referer=@User-Agent=" + self.UA
        return {"vod_id": "%s|%s" % (cat, name), "vod_name": name,
                "vod_pic": pic, "vod_remarks": remarks,
                "vod_year": "", "vod_area": "", "vod_actor": "",
                "vod_director": "", "vod_content": ""}

    def _page_slice(self, items, pg):
        total = len(items)
        pagecount = max(1, (total + self.PAGE_SIZE - 1) // self.PAGE_SIZE)
        start = (pg - 1) * self.PAGE_SIZE
        return {"list": items[start:start + self.PAGE_SIZE], "page": pg,
                "pagecount": pagecount, "limit": self.PAGE_SIZE,
                "total": total}

    def homeContent(self, filter=False):
        self._start_epg()
        cls = [{"type_id": tid, "type_name": name} for tid, name in self.CATS]
        # 首页放央视+卫视主流频道
        lst = [self._vod(ch) for ch in self._all()
               if ch[1] in ("yangshi", "weishi")][:30]
        return {"class": cls, "filters": self._filters(), "list": lst}

    def homeVideoContent(self):
        return {"list": self.homeContent(False)["list"]}

    def categoryContent(self, tid, pg, filter=False, extend=None):
        self._start_epg()
        pg = max(1, int(pg))
        ext = self._extend(extend)
        items = [ch for ch in self._all() if ch[1] == tid]
        if str(ext.get("line") or "") == "2":
            items = [ch for ch in items if len(ch[3]) >= 2]
        return self._page_slice([self._vod(ch) for ch in items], pg)

    def searchContent(self, key, quick=False, pg="1"):
        self._start_epg()
        pg = max(1, int(pg))
        key = str(key or "").strip()
        seen, hits = set(), []
        for ch in self._all():
            if key and key not in ch[0]:
                continue
            if ch[0] in seen:
                continue
            seen.add(ch[0])
            hits.append(ch)
        hits.sort(key=lambda ch: (0 if ch[0].startswith(key) else 1, ch[0]))
        return self._page_slice([self._vod(ch) for ch in hits], pg)

    # ---------- 详情：选线路 ----------
    def detailContent(self, ids):
        if isinstance(ids, (list, tuple)):
            ids = ids[0] if ids else ""
        ids = str(ids)
        cat, _, name = ids.partition("|")
        ch = None
        for c in self._all():
            if c[0] == name and c[1] == cat:
                ch = c
                break
        if ch is None:
            for c in self._all():
                if c[0] == name:
                    ch = c
                    break
        if ch is None:
            return {"list": []}
        item = self._vod(ch)
        playing = self._now_playing(ch[0])
        item["type_name"] = dict(self.CATS).get(ch[1], "")
        item["vod_content"] = ("正在播：" + playing) if playing else "直播频道，点线路直接看；一条卡就换下一条。"
        item["vod_play_from"] = "$$$".join(
            "线路%d" % (i + 1) for i in range(len(ch[3])))
        item["vod_play_url"] = "$$$".join(
            "直播$" + quote(u, safe="") for u in ch[3])
        return {"list": [item]}

    def playerContent(self, flag, id, vipFlags=None):
        url = unquote(str(id))
        parsed = urlparse(url)
        header = json.dumps({
            "User-Agent": self.UA,
            "Referer": "%s://%s/" % (parsed.scheme, parsed.netloc)
            if parsed.netloc else "",
        })
        if ".m3u8" in url or ".mp4" in url or ".flv" in url:
            return {"parse": 0, "playUrl": "", "url": url, "header": header}
        return {"parse": 1, "playUrl": "", "url": url, "header": header}
