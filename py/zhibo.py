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
    "LRx4!F+o`-Q&~?)C`AA*s9*hX09z0L^1uK8{=fhK@PGgR|NsC0|BwI&;9x6l)EWRDOS#?g%f5X)$@9ZsTW836b**>RXVRXy>$7qi4%=OF0Q4*GvGn>D2V2kp"
    "_@6JnoOEs5j%!Qq$93-=wvHolv$L+*Msd128XZMDK#r&iS9a;&T|R>?VN+(PNg#kBpb3e9LSUL`G|8bf#A#1Z^#DCU01s0`G=_ix007WvAOIp{gCb!h+NY+}"
    "$Qqe4Xc{y$WMLQpBN3(oVrhsn01X2{rka@vG)UTvQwRWLGzNx-ngG*4(Dazp&<zHSG|(9afB<Qr07<Bk03%ZgJd@Ckp#>XhO|+RkO+aa;jDtV`^nvOJs5E2^"
    "00000M5F|mO)2_Q%5PNB>TgI-P&5E&05JnV000J!00TyV&@=&~O#-BlA)r&pOieK~CMoKAnUujG8Uxe-00000dVl}`4X6)L!QE{INhFYh<?H3M350<hFDNk4"
    "ib)|w#E&nmH-V2giS_--_*{Red9CgGHLn<iNUXajJn6&q``r)U)%P&=uJX^Qp5tc<<hqCVw47h$WyCpBXlnT5MtJ@&+pmxIySXRbc`aCVrgbA>0-uZPld!P^"
    "0x8aglR-9X)V&U*Uye^Fj--?_3IZfj3nD5iF^M3IQD3m2sXsjmivFEcm=bylD3w&DiwduDsuRchUPhrxQ==*L%-CZyHWW%tNGggc0J%(=EznOjmn<ArAR|na"
    "kfxaw0+5DGDQ&0}%40LwPJ7<Btqgs}`pXyZ;6e^g4e@>{vd>P8`=LI^e_cFLuc`Z+bm;zm7~931@BsKCEP$Z}B7m?3l0iiXPt6HB{4qsXh=_Jk-(a^?TBWv%"
    "ex+2lC(fYsUMx^rV;`q<+g~o~+H<;lXrY^Ozb*|ZTBZiDmt`em;=QagK*+j2FE66zNM@`vWwKr?Vr1c((>7gDP@e_Wv1uvEwp)KNfg!~t1~Cv=AcDn!#EJqa"
    "B8Y;KkW~Q^D-;n#Q59JgRT!!&#F0cui6V?(q)<g*s})sML}04{6;djyA|i_-AfXi&D4@ZL5mq9x6k`|wA`t;&03wL76&kBd2zRe$(eIqi9t+ntH8|T{W~Mi`"
    "x^7odvBu<ax`<sQ7(rwh!Ga2^f`cLoA}T~wRx1Qz$gyCesRUj%zw~tdy_p)cbL{xOEgAcws9@H|d6Jm3260eRI*dV9BBRG<00E30LB(N|hGO?i4Ftinn8vxs"
    "7l-E~uPCJl!I_C~%}uiKCq+=8eL@z#*<<^6hmt8U0+d4Zp-uRS03T|ftg5Moq5ru#VnJpc;MaH?87xGBz)(@523A1ojm<34gGq@+0#wgS*ED8@5lWa0OTwz$"
    "1(yW2yY5KaZG%;1;|n6%4G_LDlH)DmjK5YgNUbJFp){9I*<wa<s$@*5p?F@AFf(JMElWb*8wN6Jnn=iu>aD8<(9^$X$KUT=$ENVIN+Om(>6-V(kmyQ9%PX86"
    "2xSrM@-!@IA6-giMG1p@gaGjg^n#11Ed*fIv6;FoawuuDJnGjoH8W$ih5}07_KY{Ak<+3BB3WBGGMC73LzS%N4Z%3=zJsg1LUhjU+M^8y&lN6?%?DFUp1)7I"
    "36>43u;epp61xEpq|hOoq6Zg*B6)#FBRbWrA+W56Y~KE!evk6kwaet-{X6YU%~tdo71MNj6}X;zPPL`Zjw??UMEykRRqoLEts>SjoYeqGY4slm7!Py6T$n~h"
    "b#`vS^fl`3cz4mRWp{AO-#oDMjS=i7SQ|L>c&3{|2BZi8!y+I<r^iuaql^_yGbK(cVM8iVlbF{k-ygNZ4hz<aUf@_qA2(%qi?0?IMqFE5@X5ySm8fp-k;mm+"
    "E9M+RTE`0C%}f4={hyKoIgV*ex7*dLOL<%o!0~a&cfFNT?LD5aeW4__2B#^=2pYw>WHmwX3u_h#UaMA)%Y^(5DCv4lMxA0VXUrPxX{$U;+2cNDa%{W5T6|~H"
    "-sxr=^8TO4IB;Em(=Wo#I&j6p<zW0@y!y3OD^W(K?MU=`y#jY<nZd%|$fUXw03Gf<jJ>|OWuLi4AO&Y$0Rz3@_Z#&%C6P#&_&^|~0bT?}am6|)Q%;C*g%~cG"
    ")$4D}+xl;;vDK>Zz)2+CuWZCb!$kn?PN2lWbd3N}hXEYmCPoCvF0SNWJNIqg?fKP^Zi`H16&4+Na$TX5GGMe-6oo2?u|(IyqlC+NQJ!4DPoRAsEAvF9RaIB-"
    "oO*ip<7M>W5CpnmBQWO9^1w>bE*S(;WI0ObmL!wl_kd+2z>yY25cMH7X@rnYgGDN|^qVr!YiHAa{3>l=Ots^DyyvuEaYUu71^l0f-KRc7C_RSH&}n88lWlSv"
    "Fl4b1N0(N)zu~zP^vD;<uV^6>r^hy*qDaYVco!>Gnc2YE?>s;l#F2a!NR2!CS=Fh!n<`0)O=Jy9LL}7dVMDqD#V=lPzLyEy4i_P9lpAx^M!=cz>=ji+SgMI|"
    "o|m_sYB&IB_S3)y&{d&41!9XW3DH1EaJ(-A^cASn`(1j=H*iBG--?elsb>|gBclsO0|9)2NXQuwoaQp&(8e>(+{S!U>1dk5SZz2$&g_FEEQmuKE2EuaB8o&{"
    "j20@zf-4aP7AT}1G*Y6hQAROfvMP!SijXfbCdL{S2q=hZF?~`1A4o6UU5^aX3)~8TX$wa$!%B+aYYoI11cX(3>J+G>7%Wjq7C{&z6e6*aNJRl-7%3E3EHyyk"
    "@W}z$cRyF)oH=|w+N~*K*wJ}MSsJX4%%@0mX{$sv?lS~nXwOkDv7W!i##ungB&cXYq}3!9iCSxD$XFwEEiGgu)3_*08k++;CO1$}$3eRQLj=YuTMkn8=c_r*"
    "qA^IGb+pvTkusrkUThleCW=MV3(J9K5SW%5ER&^yfI#q6Gd3B^3u1<dND#LG1p$n7Quu&l+YrDl>HiCeG%^kzzYbYDY+dV&+hFz?T9pYsfn^g6z)`Ty;1i5j"
    "CWwGuP}aqhNwJH;OF+OQXRHnaXBq^V!NCn`j|M0$A%Mb}rJMl5mQI5}xW#9O*PxRej$hyFj{cM200{V*K+#n%Oj(V^+0RLbaM&y)u#nc_Shz(oqfRS@>c-7S"
    "4SEc+Z(fkwXClHY6k!pFtXQys^>+Mxb-iY;9Wufbp9VuYy^aR`R1`VtK_O%zrL=?%t|f{RL02W)Q}L=6{(gQsIO6qD!dWa!tg_0dWlBuUc?~AVjyn#X(;$SI"
    "@c7SOR~+*;bM(U=2p=S@?2wgob)m|bn^r(@Y+_u_0LsAlv1rq->+ZGLtlc~RV;kNi6$2t^xlqc30e57sx+o`3MZ-TCp6ikmZe74bMxsNUvZs!vMqrR0W?5{I"
    "ttq@`8u6|zQyA*B#%{T`<lEhhY}sRyqm4Lgm|SOT4Y)l!oVNpo&FHTlLy*rMx!Cs-XxmtjGpRPQ1W|%4CrqEb^3XSo0F^CJp`$hru#tM{*wmOfb*SJpZmc92"
    "z3L3i&WxzR9pMm1sss)~!Mn6dW@7bQcFaZXPy*n~NV*_B0hqB039tf}ZyACd41~-qOoXJ7z_=-RRfK(NjQVDP2OCacnNS#m6@d>)v*L9GUQ4ytcx%dZn_WIK"
    "lumJK^;%7S`?PcIwpZ|E;llm=-hIz^AlJLE4oJBnpET)S9B>H{fRXA9BU`4T?9SO4bpAIZ>ue_%5dA}*J`B%d<JJ7tTL?6+Nf3$%I2!usdxG%J(JialUm~o`"
    "(l8hVKq40D73SDt5f_31lZj2pQ%_mWeUPn0A<KzVT;%YTBn#caXzO9M%Y!oH-DJo@9ZdjAykkyz!@$7Vt1_HcA<QQ;43MrDHEHJ8wi#*W83z{t1=L;eAf$K5"
    "d25Ky&@q#)p@Gzzlom0nl$jMEkxbe#z<5yu0wH7y<_N9lar~1*KMz*Fq|G!5qL@w57{o;yCgXguL^gmnAmA087&QAFFzLO@77Vu$#AQVtbP#Bqhito6UK9D?"
    "k84~DR1yi11Q8Mllh>wBYnxtD6R~Z!czT(kZd6xyE3P%HlU8O2UrsLe$?;G)Wc&Ya8?&m@SmF5fh<M&-UY>AQ5FM_R;sf^f0CAg&`QU0&y%@)9N2>s?rXtY9"
    "a@u`?&~aoD0H9`Qf;)f#fT0eR4!oY?n`bt)0Thscli;N)P9VV#KbO(v%f>~y<l`V{s*}5TY?tHL8IAZx3rO*E-v(@z79CG)8fc-f<1Ur-h!Frq?KpAX?{ue<"
    "Z{1Uab9%<B(Sdkgk%!FXyTz@gi%TVUykQkQ+5w^r!KH&062+ZE%5C*O7a#=!ApIuxNdSjk!4MVY#_*pr=Kw-tT<FXkwL2<Of~?=Skc!~ThB-6e;lD|~+<PPj"
    ")x~LN!)_Y_lxsr4mw5of14jYurJK<7ffX@GHdUa3RZeTEaAB}T5fZ8`9uD`Z>hfvUno6RR*yK6!wBOKNUsv{QB}-1scGKPpVr(iS>L?WJ7B(w44T8qo&RT^o"
    "zOSyr$tT(ggvtiOG+(!1xKwALl@GiKm^TQT^qBNIs>(dlr%KG#r@U~4GwZKV2*(AN6z<Li$>DD|J*{mt2>?z3?So<tZ~%gL^s)ky>q2O%R0F8x0QtOImZ4bC"
    "`MqF*<Q`<YMk@CM5<1&6ld#1X(1C-Xi!r7EE9IDg(V%nz?fqJ7a(Nn}1YNih005q^v!EJJO4>TA&RZy(o9k7Mp5iaqQnwFS$Uj}$`1R-9ijBuGOx6+FxFrAv"
    "5rQBV&mbf+Y%?08fsRAcM*|dxQkJliohbJ0u$%`*L*@!$h~ri<)1ZVT#LCJtZsGi1BnS^*H&*wU05<I$3_9Sj(oF&|CWJr$G?BHI1VEHWEvv;;JPJZKq?`_r"
    "5Od{*&JIxQim5jM&`xm{We-b-fIxP}tR;n;lLEs692YR|5J6iUEl8Q1xh~<63s}@z^>SpK9MX;%cge~x&1dTQlc|G3wSz&5sm!cab$U?=uYUeO?R9STfReIM"
    "4q~Vh01G1Y07M26T?#XGjai5PGvwVban)gbF|Miz(ov-#4VldP6l5#f#t;*r(?`ML6>x;)#1}C}4A!D(>i`AXGUJ#~h(xlfDF$E=zgoy60om@bqv)Frl#M7l"
    "JMpmg2KeUs%F65~BMzHwjHI2rmwvIx0w6MK4N*llo3LTa1So`ZwOr}ekP<M^9c#mr6)`kI?v<@=9J;T-$<~v7O&YIVtCa{S>epoi1lV=W;=yH<=(F2)voNP2"
    "X+nUmvf`MHBH7Fa(ow>gzzaEjP*#Bua4-N47f3fs7jyVpFD&Nm2$_MihdZ^kDS!qvZwDQ27)`#=Lw?k23mn+jqdbk0ZJ68-B~wT>)DjYOPY<ITM{f(Zkx@da"
    ")F|6}y|_Fcx6ZqVIeHdLch0(jfcT^+5MGc`fRB{kT;Uj65ulw%#OuTe@kpp(U<N=T3<TmH35-G@A{X;pmNy+Ur-BR-R01*zoH=4d0TbmglMxM*wTm}5ckUsq"
    "0f>Sc)c{zFxpFmE5Gb49j)_e<JQbKU5{7ha9T?VYeI>}48>Heuioir86=$+ff@um9NP+-Uy~-p&5lBKo<5{4R09Po`w)FiNT((5Y+AQgtTST_{?#-!05fzT^"
    "fb-G#XrA4?HQC=K45+R5DW>l?!Dr=noJk>8G8vOHOw59^3=l<v5e1S#MS!tY6oCYaEExqO5EN7xF_8$MMiCVm5P%O8qh~?y9C8e~eEg7;l>vOFB-6>v8Qjz5"
    "GYw&x-5Q#Mb6H*}Y_QO0LS9rimit^_!BnY5wTjBA#s$i;ZDPkdz=~Sub)GZDB~>)q-bJGC%(TbmPa+`dq$&|B*c+~ho{QFsVPaa0h>B;75=a(X83;o8Jg;-*"
    "TRqdo<Y6L7D}TG~;#($gE^~L3U#1V&*FOT7LCND9jtyJQ*1td0Jv+Dcx1<sgU_s0SB$KA!0J|P9vupK!BtGdER<iSdRf-AS{?^8jxJQ`f3ZPhJe?;;vtB=RX"
    "xcr2_Zi5l06|ZYXnJz6P9%%t}c4_r_<|kmeF---62#31$u<0il(0dL{+@zO!05tVaj4wn3-{<Tt$1i`9z4Uf<;p5m-y7Ru+db|D^CCT$--e~jsr`G)W_2YO3"
    "APbrG!mT%7i{{q5*)=rwZia?ua$zyLa@7+LIvN%1HQsi7cYE<)paWk8QDaKYHQueqU<9`eb=vlPL9!5+Cz=F(a$zYDX_EH2n;uU92L>yh02;}d^g8VLU4nrC"
    "a?2}oawD2;hlh!-%2Dv~50c`mm&lormZ=9JW@L|D?-Msgsct#c-$vK_FBrTg!tlm0>D&PmYCw9}yvP<!&R&lDU=Q)nf_ztd_+J)>i~@f?W^B}2)KT3fa-<iS"
    "L6)~6D!4k%am|J{`Xuu5)r;BHFNU_=WqfsfVBR7hEBOt&E_HWq#J~*-&DBWveP3Y!l3r!|TJ$F%NiLuhGZU9})a<&;o{M(7eU6lF?hD0hTV6<e!^N#AKq_lt"
    "39Um~g+c_QSXUEscTg=dk`)nIx>Zp3aP_oS@hoijxS>L?NWCRZl+ih}%eq&h4>Tu)vQGKg@>1P>dZDcXr!RRl{GFP^-U<Cb9N%E#3rb3OlsXm+K1_)K5JIHJ"
    "Udb6<?uowX<?+T{yab}t=FL!a_Wbn{wcz}#4s}UA(}je)**ZsOvSHMpyVm;J&Ul<OZd&A92-H*EdpmbMvd!5oDjmcms>NvZ1IE)7%$Qj8hsPSSRW?c_3@<C1"
    "q9!^j_-YcLGFLi{(?~t1jNBN>HtkT1=sSt;yip{46<W7lYg*FLhEBLb1|~3~WYQFdR7)W`$vbi+$e9LE7YL7kMeQV!eY7;maJo!$)zihkM<>)cIUaNOi6LDR"
    "us9JD&E(zD)!RAx-5qf#j2RBDvV{D6hYt}^)!v>G!g%N^no>2T7%gQEH(CMAq@!91N~<uy<!DEwl-7<{);6o%+|9h(bIf(4A<KRY#*YcF?l(>pcz8WP+2hJU"
    "5xO>|Y2z4C$A}Od0qm{EJWl;E4cz8VEA(<^)a!~fh5RqoeTtpJ*>7f*(a(~*{lO*5756Tuq{rFeEHL~Xx1D1nG33ananWC;8Du{uqKx4#=1y@Hgmi5L{VvR|"
    "+h(@%6x!=Wb!IYyS1@Bq4!|N@y2z8GT_H7$Jirq`Eqd<}0&NmyKJZJV_YHG(;nDT^IUM|XcJ5QeaW5ekPU^6CE<noe)r$~3Adr#B$skFp#*LOpTLl8i!(Phj"
    "5|HQ1KqstJ8l$^(Pi3mAIAvwU9rZ5bx5`U;8Eu^C7fbSVVGGpFBJ27U*LZlB<$nHs<%34+-5%*j*LZT*$HxO-E|sa>>1fdqC}iFd;lb`fcS1SPQ#GTQd9B5*"
    "M^m%_2!n`P9v<(}?Aw11nCZ|Rixq@>uNFikdUf>`{WKj((wB_4Ysp{LQDNuE(1>|~CtJHT<#s*>s%A2+JkS7rM~w(UwqSrnn4tpP0Moa3hr1F5J}wiE!ku2A"
    "2@X?+?u?F(^o7c#3ZqFwrjCk;-F=}&5hGPW3df|92MGpccj(uSJ^_gElf-q~Wyf4~*Fe`lfQ-9@T580{m_oIKDOdvxhA9MPWVLMRM$y(5n6$J*!6BBxB!i6+"
    "$YCdn&uFfUe77%Ry({SG0WQA`m^db4@XjD*S1w&RCCQ4~MgH_yQXy&2UHg*~BC@N4#=rrQu;tlpg{-1Y$!@^*Zv<q|ZX^f~IMqM{LMxR>qB@1w6^wJ21YlAX"
    "V;dB|YDMxqqMk-ZcvaW%b>3Pt4%>!gp1tA#h;57`e0CcOv$K~-YPG|kXIFE$x0q;p!W0s_q=aIM`-r&YeC?Ug9wyh=Vlxxc3kWV=@Q#*hjM84yT~v53Ju(Cc"
    "4^V&rWKSFVmmbV<tKMmZzIeIGwo<f7P}t#Nbxnp9R)Sr9DoKM<Ng%h7#3_1-E^Zu*?!clOxPY$75d(Kpl(tr+$z>7I42(IsBpimL;{cg>gsvRkE=aS6@=-f<"
    "t^^$=7#l3v5`-m4Ku$7A1KF}2;S_;4bJ9$lBnFMxLSaS{dYzq{d<r|N?Y5k|dv^R;#nN)%s+6M1C`42{v39!YZte~fWRiO|O;K}kWDa=Wx+I1-t=rtYVnn|_"
    "?9$Dhz#_i<6p@hvL_r;cn9A*!5t}YUB<9{{yvzd`<YheF=@_I4u@OX0VoA1Hc_};>>h5+JXzdL?tsfQDLCLg|Eln+$!UaU4)w#yE=rDtg6%J<(<=nsx3S?0Z"
    "b#NSC3l|9{@e!YjJNk+7YGKPXVoAS~I1W_VqHRU+8aOV(M($l}*v|8PCcRNM&D?aPknv>iVc>{th&vS`mDInYuLW&IBnbqw7zH6_UjK&wk&ggN;GZAEgKdoa"
    "#sQlGav3Ep9)-n};%KCdu5xCVCjf~kn9DNLWe@j&Z}W?1h&wb~Eq44^62q9aZC?(&20#tr+JOtu!4pQ^0bYGwVdLBG>*FKcMDn$uUoTQht^YR2innChwUH!x"
    "h>3)g+s?ux;CeCZzj{fQzf?mI@Wi!E@-e<<pr<nmxd5n|BS-{@5s9w>6xEE*4J{(L5+Gn1jEW`@iy^F%KurvWI)Ey|J!df|NeSzLIy=5&L)%obV4{(BvW7uO"
    "ssM_@MOZ{aBCt_qR8>1?ra<O(3=)YmB#Myk)NR+w6v=zQGc{u6gk!KW^EhpxSVlmB7>bf0Z4o4lMM@>=DD9$%xIz^Ow7^9z-5XFH50T_PS3+`TA806cv{LnP"
    "3PZla`X_rxWjWrc3(`Z=qey#R&7sX1ci!dOb7@~7Hj~*C$2HpNv1uCaK&2rNnwVGv0(bEmA%;s02rKtB4De4jI=nqRyc@S?xird^5?PKSBIhxYTkYV=Acr`L"
    "EvbNt0a8*VjERB_N`*s<NR~+{!bw0dmjtPDV0mj3O#x||j2^o{VG~^}A}MFLc8mDPx^(BKTJlKKa(V+=hdxsuU2cn_%=BET(C}5rmnumLLJ?xDfilflYu~f&"
    "fIa_MCSjvM#sqt@r(}?mp9!+t7?#P&$t}ZALJ;JVaW$GxOlXiVrmZ>iZHewgk!T@l%-E188jn{uvbf`wi#NKsxO4dVBx%`$UwG1_*(fxKhej%dHu_kRMc!6g"
    "3ZY@7Duxv+beojQ7+e+=;$@^5?N?Q0biu>I)PTtqf_7%Lv)uZE##&zR5|G}aQjF;@P1Jx5Ko~(&l3oZ7y697va0PygiuThsDqn$<CLxI-!m+|yC$+Xj3E12K"
    "mN12ra0F~b@QEac(Ae(FDIJPP`N3)4;`Qs2NO*8>JKBPHPCkGt8RV$}02PY8<7FJ0WoeTf_v5n8>gdjIyu9y|vBL)F4OMEK?M)3laa@Dp4gFTyzGbkpwZl&N"
    "aVvFjA#W{%1`1jxR_alnA=7YToXIm?q9yHojxrUFI+U=~yljZ5Xz490xD_y%;O89HUtPDM4tWqyHOXR040Z`Vv5zm$!bu_P@<{}a^PMDzf^$6Edg-8|bySLT"
    "WQo4}3!Hj3;n!g}Dy_Yg)3<Ick{wLAwtN+AbrUOIfo~rMmBb9O?T(1&Ng>H<#OwOL^yLAGj}@mCTJGi&1egz>@4il5BsBV>YL@4%W~l?fc$qMiVzkldj+?%X"
    "_I9MnIx1Wh9yg1Z&apUjbNFkH=NSZTaGNCbGi^vC*=Yf3x`~w#U#3KmeHsPHyv9oqE+>B5yusq)dTj6b8~D=25IyIXBu{O5y_Ti!%y!&|cD)!Z=IKHXgA&Q{"
    "07$w4jc2f}PPuWOmx4$ap$w$a)s%_180h)F|7aQjHhkH{X{L)yE3s~8r>9;vCQA80l0hBuNC3GPg*|HNP4;X!%vjCAN|kV3R>T<Yuq+MR*K|OU)px=2XOnMz"
    "DgduAZ9uPNO8w17h#N^nONFc7(;!Y7{sX_&z0iAl7wt_Et>ZD4mR*#klIwKf8crJTfOPa_%a;HIJM|Jt3CoBVW~nzRGUms;e;*SI0!eBc7;MT=W-bUFVi+#z"
    "vLH|7T|l%QLV^KmW8D{au@XQre5d+yht5B+gnVz!QseX3ANr-ANgv)*_f%p(_+qIgk6`t}l#&?B06ik3<S0T14B?!lKd{tpfl#4;;Cuz1smM5}33B^ELy1Wx"
    "6h0%2YgSA{a5}|k+89i#E2@?SN6m1RekUX>!t!OsDS$ZqOeUVVU>y0RG698o8fH~n4n0zF2oTsPURr|!Du>d2<}s^uK;s6Uy@wTSMgA}6DJc)+XhINAuFz}M"
    "LlJta<PLPWu*gue&-A?hO0`<9y3prNMi8>$O2O(bVBDJ<9v>@Vt{n_Z%vAo=a3q<&YOeCswoFXOrO!(j_%zI71)Pydv1u%+NApYDAq{X6B!NHF$^v$cP^(O&"
    "CT6p7p&1X6xkJ+zM9iivOE#x5;(1z;-3t&#0<4jq2%8{#X0uIrlfEfpcVgJujH(RY-?(2dCEBD{v1w=dEV+cyBBY-yz`bPWqOVIq;ZmwqN3NX-&eIsZwdw^4"
    "L|&eU$m(M7;%#-!j2WDVy#I&G9&-b8DbE^}3#XwyZwt)AFjIhBX2tJ18k!K-I-SkVmwEnwBXUA%k-T^pjjx}2UilT9p@GVLE~U))$stMdr_hE{lt0ziO8MKJ"
    "Z)rNqgyo7o`QAOOX;>w#?RMi5*is8gk*i3s7!-E;r)d1Mu-n`V15;wt#A&`&XuTmRi`-LOku{Xq6kXE)w5N@7%5toY1GCTPQPE3P)iojEKA!U|g8l#YT>x-V"
    "Di%*v$m%Sla9Df?HW!*SB}x-t8sfaxV2HA!T$^V@tx_-&hEoC1Zz)JcBY02#VOHC`ggf9f#}>A;eb6Ts8bl~XS}=jKZ59=ZR;&(`wF7#2b5o16+^Axj2|J34"
    "DQa4BBfjyuR(KdHDk`EzF;G;9o6O(|G!4d*UP&e_QVLv{7nL-UNw?iq$iUFDEQ_RO>M==ZvWHQpTuh6DCIh8y4s$@uoBu#&-gyKvSQHL|0)ea9)Mo?^HvF8f"
    "<deDQ(k7qDDHbI2UGNG<@OM|-Ikm7k1_n=iHq$!s7zo9iKs@%2ArH7ZqI8`P7)~B3>32TjsVa>c6;*%c2ik{t?shLe(}BGA!@UEXuC``oZI<{ik%+@>6^FCi"
    "-GR*a_Zmt`2aGUKP|VGxZDy>7x}%CnLJ)*ybDYg|HW&K6o|^buZYf{Ouhs6j56+h+tOt4SW7zn55PwWKET=6DERD6!nqJPa$`-|%+m=su-P$Elp2-Xt@*Rh~"
    "eqK?|&5EOQAJXS8=57NyB>wb-lTgj5=L-l!(mBk|4MX2}_pE0v%<TNT+oZ3VCU2D*%SEPUZ=aO)md+687`^JcIo{&=RaeKH!vl#(#l5H9kmWpPKP@(L!OnFQ"
    "&UKjwQZvZLev$8H^PX+2&OR3zvYrzGxi}m#N!;<C4=)z3344z@WsIt-_v)2?c|~g>RIA(9I2^}__fI*ePbu<c-znMahO<Ks{5hSbtxc8e6m$kLilwrtRc2=E"
    "suy<ndM)>K*Mo`NrSk-kqFJV<s_LeC=aN@T&!4i$Yw@=C@7?9}`*+u!D~{jL-1?*6Fp++YJ8LHmT`hL4Ev~yS2XDt|;Fm-(T<uwo2{Dob-<+rzd)b-0P4C!q"
    "(%eR%@dTQ?^<0O@676+Ds*JlkDy!5p@%Eb`41_(=p5T)`i$<XfwO(+l>ME6c*c_+K_)loiX#e9a)07G60iJ5AimIwAs;ZvQ*S1x7JVwJ9>o?Chn8Ko~#44BG"
    "D!r2h+N#XmAZ^>f6R>n>%c5x{d?kdk&AfSqcufpX#@boVc2UcZA7HBIFdt}R8oiU$F@;rBRUV-1J#TAI8u?mgz~?&%_sura1P=$!aw0u^PG>mh807i;rekv)"
    "P3LZZ6R@$Bv9+c+S#mK$8fJ1jyPeF&#y4`k>Q>K1>=B70M8LV0P7+KV4?`N50`y93o^#mu-3yNBQHpWn+1PL0`=EIKgb{*t8Roxd;XDQ~tLG|}dCx(-KFiJ-"
    "=Z!yO*;RLzUg1=o-+SopVFN=6DKOd?Aj6IM9`TQOcFWIbrms2LJ?!3Ng@?VgT5LX(Nf{ZL@*cT%s=kBf-Pc)n(p76cJibSouCF}ovsN&xAm=kkY997(*~$VX"
    "f<UFw$Xgs(5K5YONk`vss$KO<(YU+i3Z>mn4aMPAY??0D|Ha&qP81{)(h3nk"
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
