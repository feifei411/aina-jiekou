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
    "LRx4!F+o`-Q(5u2e?b5(=U@GB09z0L^1uK8{=fhK@PGgR|NsC0|BwI&;9x7PaA*K~?7i3l=ia-yc<+wQ?AO*Q6t`8m^ls8$Hk0c?c0D=@uR^jZA;#u?-vA57`0uB5ixy1HX2t*pCrJRHXrKTjm3$Rd1up8kq?(?FsD(s*>?H_*5vEK)06{$n$)Tgv)jXP>nlh)UgaPVk"
    "00x>2LqG!{01SgkkZ1uDB+-&GDe8GoKvC*#CQm|S(7*&>fB*m*X`!Y;f@EaCm^9Nw6wr(+c%wrI05sD;00E|fp^>Mk0iX|2hyVZ$13&<iQ6eJ{nw}*#Df%WFK+1X($vqlr0MIl505lI%KmY&$01XC$DHB9ZJyicxkIH2Sr>ZnRRLDIck*A<Wo~G3G18M*O4Kg%(Oqhd1"
    ")B)-M(V^;kf+Yw90S1~QCW3lX88Rl5(wk7zO&_TMXaK?n5s+;J&;SO5)Bst=`UL2J2!Ty_OXa1b$SrXxY_~%T<)skv`opsfe@`dt`;+kfkEnS~?RnL&szM}Ij>*p^n7=>0(Ea@`HZ7~Y3vtNmN*a%<orfT~8PCjFF#|CTQtLcck@4}LYm2dkIPXH$ms;mybjXfF>Zf61"
    "1|lPqD-A^1Z&L7fCix`l@>MX1!U&N_EQqW|A_Br92&>khs2?>7iv1d?FeL62Q7WlRMoO;DR3|6U>a_||of%I+&4x2GVML_bK~zyl1<GW}Zi0B$T(EIefQ>RzLYiby3PKq$rM93`DN$9*BRS4aMAE0+U$kIP;;{q{e4LOv=<>-nocrG<*8b_bxmVizdi3c1JGj@r&KUqZ"
    "u@*p3f{{R20)&Fa2v3v}b9@M*tVBdO=;yFosx4C6MLim+Y)?9axp=WbVNvuhn`_Iuww&&sr4%z>SK#2%g{oj{33gIeJJ+p-NEsJLd%^Bp$qdzoY_?0qYD}CnZ8K%n1qt1{wk;(&Hp_3!AV_brKt>`91Q1xVD;OdIMhJq)!Yl?bRwyEhsEWmrRZ)tftVt9^h>|GA3Pl7~"
    "3b9pHR7MK05mk|jL{Vf!77<ZmiVPT`6=Ew9MlpZ_ArKZQ10ahCsLrImhZW(ne0K{cQQ$OY+ScYXVa2`L?svC3-Hx|-7)b^Z2?jxoA|R@$C^9ibML|VTSg0y7WLTi0sRUj6-1+)_g_#>#ICXcs+B5qCsAbi!6J<4V4q^zWH5h`dMMw2nfB<8YusDs7hGO?i7NTI<4CAhW"
    "#PY_e*#*<15Lt@$3ydmCj#E*pBiHZjr!NUIw!NyB2=}Pt{N(^Y4xg}U)rm8&_wqNWZ|d^|;m&d}xe%601q=|nq8!;!#yD8SvqFIiH{&~8FG7N)SPV=;wri1g0V!K!ToR2hxNBn+LV{Bi#S10tRKsuu?W>*Qq{%Qs2;>!V{_%<?iIa#p!y>>IRBlWQ@&KeLg+B>#dgkOI"
    "rYMq1XK_?A-LLTV@2?(qQ?mgyh*KHI@>Hd;E~DE@2e~70SyJrYN`A(t7d+S=$_NESYoeD^Ghkh5t{v0ezKNNY4K$Rgpk`=au)5$DZasl^;Z)~}0AM*-uA8rGxZ4AKrR|M?@Yi0WpLGazysKFts8(4KLSoTTk_69Ne$yjRK6~&AuTm9sCb~y1MPZd;cwG?4ktk0KJjUoA"
    "g@qEDW{NC%`M$jxVRo!BRo`l6XqRZ3MGL<0h<`3HgJR7nhsKRWKW6>laVH%Ua@I4T)d0?4YPO*Qw5SU)4;NY~n^Fg(qn6v$Q`E_sUHmea&pbhqp~0lv1~-pajP%)6hyef^zyT2D<Kk?ZuY;-*E}eQ?IOvN=c;Ndk{62eg<FLZC2dHD=-EmVQTB2pUb2%~dH_EoJACZr&"
    "Qc=(__^235{|pe|E<bkx9H%W4E&lm%V%{f=I9>ic4*RI8U0<)!@AW84Vl_Dq0D-bw$04c@bX#PwLiJo2c3d~%Yfm??J0w`okT1;t#)s=snh7$iCf3Wl_9eu8>+!`Pznk;^QKH)2^TqG0nron8I4F7EF0S7$$jZvw#{EtYeZd)MZ)6zbMvCr~0G5%X4-<!Fm-`^1fE647"
    "2o5f$mYSM{AxKMkAfTjyUkVXhVNCcXbdcn#Fs;V-Gfcy$Ei0~iD~Mz&y7Sc8ge@ph391~z#U+B2f|LN5a1qV|WME8!>h49~+}W>j*XLG2vMn)`R9JIz-n&C4WWi{vDGF5)Vu`oA#kv`81sUbQ1osD@zwAV%RaI4ArmxQ|@0r(HAOu>U3aHDS#sEaTMQkDy7|sT~u(-c2"
    "pUMEaTM%I)z=7h9SfZplj433NldRJWLs6$YTZDEO1BR>Y*f~)xP>d3sjBtETj@Em|P<Z!Ue>$jEWRxb#$kl@-gb)ZhuZgnxshO7I^=&(Ii%JkED5sa)a49s)cpAAIS>}`p=HpQS<O-HRprUD><C&^b8)335fV#l|(26i~nna;CAvi+0-nHepPWU&jLfa@c=e0(lneXw6"
    "s-i4bLKR1|<9#wVfMND&xG<Ewb?R{n+NR3tZ_a@m7VC9qksNMk&+OJ$yTP!NekeTFrJh!}j*TrE7zKO^u_Bsjp}zB#t#5}LU&0@mgPN5MM%1avMo3u@hBs?~;$k8oBLrZvRxA-%h$yi|An(yiim^o)#e&GHC@L!_10jt7O>8u(2_Xm>majDcKQJ=%VY5`sGRca7W-TWx"
    "?p2sWmQ4ahAd0Kas8XVgV6jCcSp;B=P>RMyAru9R5<!rWButRo`T~F*_3ZBcfN<*S^k+sCeDb(JxguE;Itkx{)*Tqquz{Yk^n^nT@*2|D=lvU9au-2pm?2c?Bo&Ed>haiQLTF6P;)}bWC~}oG26RkpprMX}_C-R&Yf-FC<#k_`??wrFqvTU5gd!;60I91&<5d?JC0nc&"
    "0!GjqH4Q2+TLS=r(5Pl=GnN*`8mUE2APWp*J)^!9BVch20^X0zc?Slo$DxO$jJ7j{9=r`jNw5f>z_OZ4Fc8?ZI0WOG;hacra7^AXd?FT<*~9@GK^2N7$j}_vuLi`az%WoN!2ptR*vQC;2(ok<MaDIvUor_X!N`T~bjQJ*G=Kxz#jIT+-k7spi?^ne58<#yk}QU|2-Lx#"
    "Y!#<;i)RseXfnyYy&<m6<%Cu!!Xpt_v0(yp_5QaE=V_MSwy2LylcVL@Y{r4vT`fStQL%3Vcm<DD3@$}OPj1|Jc?NH@=lT4z^17`VXjE!Ka-}IJ9GO8`R^YthwpeM5&CbYHh_-bcqqJp;y32a|65a@XMK7wOO3?0s#x`|Gp+NM*4vGMGK&{Z&dN^>e3Bw)!ysQ1bRjMJV"
    "A~@BeT|lr_wHkKNqMdgYOZ|oV>L}{Fh(N<7PLicgN|hOiKzJEtpi0u4gE#Atu%>2Cag)mEEP$=v@)fCp!Gtwn(uCv!W?)gHq83nrwywxYIBqu=+t+<b#ts^(Wee!KtwSnU%FXjAZ#=k$@lYj8R3LE8ge)Xp&URuGM-Ids29DLFV;8+c7{)S<sKGMp5KPp;hnZoI@Ci+f"
    "7phyqF_srq3hs{#ugEZ=A+a?YSxo!-^b&y)kb2;)_s|}CR5f)K*5~H%#=ss~9XQ&OOl?~fjnZ!UonX_NZFJpr=St1bpBYLloLrrDlcBxWs>cT8Kvh%ex0?Ce5Cr%1L4^k(fi<a+cm;3-C|E+|SFnc0j#{H_utlr#Io(3qa`KMWGlxA@%2MRRntSLyaIHXXau-l1L+-5u"
    "i7DTP&ONog)^|et5EKR)guArUqt@|=x|kVcN^dflKV9z-7BgV8D8e_~(aqiHC@5E6*(i3z)h^o`w`-`}L{4&wr7LS=edFN}(<{nLQpwOmq9xHOwys$8XGLyU%&tQs@Bq3C!AL=*cgRxL5?d<<SzSXz=`<xs#;8(kP!YuQXvYEp0<Z{#krmhot?50Vwp^ZTd6Tq^`NQX0"
    "&Ji&V=x2Rlt(p+GDPUp7kfTfuKfi__I6VR@ZNzaIK}X!exK2aCF9J)&Kj8$;t#TIDh+>vP<U->uei!`Py;U>}p|*N{kA#-nf@|T}cypU4B>RjGeR;yVYa|108Q<_%i+e3Jj$xl%hL@Ww%c7&m4+G^mfepPf9A@&qcrgoMJXOwz3c(r$xG+V*ru4l#L)GP>0s#QhW@0x0"
    "1^|HBN{8N1c}>%soM4JZKuQXQDo!DQho$Viy!rU#TeB>TgAEYpcW~J6$FegU@QS4)#qff+W2ms}gO$uQ4u=_XPdNY)e(y&e#{OgKcWsXYX}F+gVJ-^*SyJ!0(_M3t5UfzqUuZy*N2LXT6+=>m(!~O_t|q_M>$$)Q0t*c%2FSo(%a9-|&yCi78PP!riFBiI$!g0X(t@qU"
    "xDX)C1T=gE@zJpZ2d{vL00n{&WJL6{ssI$DoDo}i5Dg$Sc@NE&Z$@aORK*q2tpb%%)xnMlOf?9iB2`7Bq0Z>^x3ul1lBlHdH;tP?ZN<g)hi<}DwCvaIJ=GW{(xJklff-n}(Mh~)5;op&peT3xzds`{kBkCfCKE@9I$ST1U8Ly9K!R~Z#XVwU#{OOO)vV9&VABaEwzVjN"
    "O6%9?0Ub>)&M|&)G{GotDFt(#RR*A*LJn6%GHO79_ws6rOR&IjsnmliIjDr-EzeMmaD?EBV&ovgO(PV8!vvXIW^#TSg8C3(WdvJ|FacjJ!i^jUP#)jarndqFj4)}p0w4er))sn)6b`nIsFRk+Cii;vYv;I(HWaPI5;73icS1dx_60`cpeE|E+PEYD29#7Qvji!bzEVSt"
    "FCpA~w7klOtgFt?9JH*vRu0=?H62+Hm??&v*o|xFK&vL6Qc;t)5aR(LKzbTquWsD{F57X@3-*rdns6y%oD=}zoVwc;6cNj-0aOqnMUAN^hEYPk62qpiK>UiKI{}6#g~nLMbLtAPEFH1cg&0}5vK59R5H3@=K?Jmtwa<I&IGAigRy7vAUU?^nxTA*N5_${tN&3EH>uAue"
    "VBo=2WXi>7*O8ez5Z}TduCCsyB#n}XwGasa1&um@A_E4GS~ql!TZn&LB<(M8*I|4$&#8#gQKb|yxy<^IWF#EckQ1QONGt-?;b$h8y9F9EWXLdjWdIAb<j0gj5{YF}QeeO#ecK?6gCmKgnWGeS$%jGJ-;IZ+$VWHUS4ZIaus&|KGID<JuUBc@svF=VSfZXz8ELu*Q3xBF"
    ";O(+NNW;VrIbaTp$X*zs%$6u))19tN2WTS031rZc*ufy{*JL6BZDn(Kv{@vxqi446Zew0z@>-EmCB*R>MbnrLq@#pj!33PYuoaXLcwhhri<-Mi7j!sUFf8Wo26<LDhfBHDDS!qvcL%b&OE+!l#*+@6S6R13v%>q07gKF)-AYP8l;#R0xp#hpXc<eQFwGDmBPtp;-mrEV"
    "hHHH5xO>y7B$tHis2C85tpSVCP+%M-I2T2V*<(REkDJ+rCSsAPV!;rg?o5!VFzZ6dTcf*f7jC9B%E)xw<|)`Zbz8OqE*a=kLn7?&<CVIl{yj!KaUqZ)txN=nyVE07c>;?e40TFp&H${@ppxfDE8`l?FQmDXL$sVh5m*R=Y9#hK@I4lU;virY?{bL(1X2qj0j$hOz$=t!"
    "TY5fKxol^Yv|Gw<bq?F>yLP1vL{>Y!N2NsGQN8!BeTT_~DyAnrJr90eJm>k~fCV-T7A%UOtb+s*V1z+rkWpYPRYf2{B8vt=NW=vd1`K3m6bQm1q5=>B-#WDFKEs8{cK@#1fp^7_@-AF=bOrTt@+o*|lp6rMTnvTr%*miK5El~Qg)R!5sF;BP+>#t3@bd0r0W$E5!Um53"
    "f<h*V=@g1es%f>ni$&3>Dre!&nFt3tARt0MI0ogC6T-nzOe{-Lkr7Psf=L2o;e`<=wA{uW3B=`olPOhdt=|t5aP}9Z4tbO7AMFKvew?|uh<kpbQOlzf*Vp$xr|EmYNl&ng0u5jys;c&Tgh4d+e+BQ?_>gr(4MJt;{@e)kZvSfHL=!;c6hS-823K`S3T{qr-gM^j5q-H!"
    "jaOdwtP?{@Y98ZIh;{dB^?BnYP^L0zOaKrE$6fI7k_u@(hdyouHFW@L>yr>y00+Cz++Tw)f0B+#d%Sk@Z6@DaeX#X+`|-t(;g68h=k-ak+4Jng;0u5$&$09Bsn>iqCwijIH+J{wRc?DsO(A+%#~n)gHk&JK_^R)_44@k_PXd~gG<9|FJAfjj#YOLD#2a4tvH6}s>xR-`"
    "4N%vzHN}s>0g~!^fHo1S>1w34tdu|w5k$Ql=yXT4@p7$E68rlHLrPD>$f|-SxJE%UDk1Byu~(|}RI^Qm4bJvfUE(&Ciee8A@CXga0qat=KumktJw5lp9or?6T~~gGK(Flplh2t~G`F>q@rH<z0<{n_(8wZBlg4z6w!wd@A1?{+_I1VLp?Bb;nt!4T*gxfWIlE0ge0SWS"
    "3i=K6!shz_VE{x#^C#<g_q0J*-~z0g{?9MJ+wRVI{tDgGZ^4NvYwy1dZ-eX0$hD}1f~i{xO=vZ!P*|D@%-mA<GXz?cNeYRrE|bM>;p=Iw=8S9}_YhF4#NH^WWk)8@M{xI09?uth((2_?1HInvV|2{J4Yy(~euJ#t2e}Y;hv>)l4p6+1&B~AJOD*zaL;xOwOkyj?1Wob4"
    "Jem({>pC7ju>f8lU!4Qzx3)nmU15}KCsULkHL#a^XGrY^%s!L%+TUAQ@Dp7fmpszKH5B(=wY#9{X6=@h58@70YB+fW2GbPGnq6KHJ?p8;i^@*}bQM|$4yjY$_W~@tmv_MR<9S(?*z@EIvta;DAP0({S?EPiC3g32s;X2n&~d^LF)@V`CXl2uqF9e;zPpjQZVV6tpdx*E"
    "*vJ(vOiY%bRd3Tid`-%9emTJCJcIT@P@Ru>2LMD)UDxsE)R?pw^dO3gDj71Qb8ghJ?kF;BZL-qaswiry8q$pxvInvDQ1;SMtpuf1m}q)991cjtqtX?P>LQ0*?B}yS2`ioP=C=#!sv)cVI4Z+DL_*dUL~lSvhD+1YKItQ#6{a){BJH7$m=66<4gDrQTr%_K*3_gD1{+=7"
    "!Ged{&dqti-P4tLcLSF-udw=g+Y3M)h9QPqdDb#x2Zth^%%Vd|Hpb5mqK)A$=FV{ySm^2r`TKI4ZJOJ{Q*-SU)ws!xUeS#tJ3xtZ>>@s`bXlZV%tRakYuR{(C?{!>ZGt+ftssU9>c{Pf!eXw=*Tpr3VDLae$+A!b#HfH_Uk9(ODi#q>Y!nu1<er`Pn^dvCAo29;)GD1f"
    "U=a3{NlF~6LHVUAN*iveRzhr}TC-P@l=hfxc?bntV0K)Eh-e}Xelc`B16cU4?9Z_&R)W29YnD!3xvSl}lD+j&Lf?t48X1HQoB_Z*LFO*?j&u~wX!f%;xV5PIcmM#1JcXCV@4UUcZ{p=0I)m|Iu#a`(*n^KPeME;U4zuKUjJJX$bXh1b9asvH4sj70{ZYtKfzLI~8I?73"
    "JOR_4s33v5FnB;lN&;^HSr?CsjmQZl+74_4+WkNmpDE|z-`PvOiajI{2?HR4bAj0rHrj|lh>B+g9rXYbfG2aq`CdG(`-Cp@h`1h?7(5<^(cd2sjJt$f#A)Nq7PVH=su&u$qMK_ZtEWmjkFd1Gp(guBj?980AUvcU$ZjIy>0w!QaHhMfiPH4|iR1A@W=PbmRvu+aX{gB-"
    "JFlV`d(gm42p5N?cws}xR8s@TU;xP2bM3am)<Gv^w`hZRQ?`?*tq}JdY60Sk?oud@^9&0Nd6)!XQWe%WDUXttQ`Q7MMggVLw%~c}6iI+JUwDM#B6YYxL@cJ3gLQ?457C<$1E7S@qb9fUcR=9;RiKsMBPI$YE+Y0xoh_NrGZS<yF&T;IsH&NS0lrzOw@H3>x}fnUJrV>6"
    "4^V&rWKSFVmmaX=SV4z_zIeUowobBr13H_Lp)T#ENC<cOWc35M013CS>l{7>`@Lln?r(Ua9>{>Nq=<p+s+7W6NwVrA;||DDdv7R{Pssqq_=~LhzCPQf3HNi#d){b!%=%^5#f1o^6ha&oQ2DASaR~$+eKdgJa8LsqZGbmGxqfrMzh`L!##dz?ot_&$-4d(QaU%#6MgWNr"
    "@x1Un@TZRhgRNKNo0?SG6c7$cyJ{*I*r$hyU1BY?@z8Gc`T$k^cqt<y1c-t?=Pl1->NxJ$Y<e~q>@NVd_ZL47<&1(1j3FTibPDWfSQtIF&&2NwvG4%P=f~}=fE^nFQjo~>#t<q>Eqz+o9}`72qM_TTsr5h)6*eLv$eaM;eldB$UC1J7=uW)B`*SYoalBV|Mu-8@I`MW1"
    "WB|v3Ta?dlO$!&h&Cqpbj>m@XIf|j^#Nl^pA+ZoU$fPH6ZpmdgHv)<nVs#DY4&TA~e4iqo0E@vUKYm@<71fpswj&^@i4?w+<;-%d2#957MOd-q5QbRHv8KEdyW9cE=M#5ecWI=(==iKew=sJ9VGkXHV*un2KnN$LP(dTT2m<p<paX60+3Q3;p&wbOKrGmT$-C#Ei7DRe"
    "*kB5t;6!d$=+cNHedF7Ip4)|R)$^hkfO(OmcSvW6s6Z2l$+7@g^jJ~?z!<}q5ftc*=A|zpxg!Ly#@7@ZKx9)fR3U^?+`uVSCuz_xSdZKR>gDe+dX-BS3Mm&`C}b3hpa`raRfI$$D+LxT6zES9Kn^3E215W10a7S<<{LG1g*IaSrxv=n2*<o;Cot@Vf-(dM#8i+2$cZFk"
    "Dp4_2N3tl3phBW-fLy-6cc}y2Tk2cwrLr-Fb_R6uO)Bn2^Q^ki9r*xY@;-C`u&8{v<N@sX>{qEU>pqI?(8#iY8x;71>2*@2X0obksDMHUz;cOD2!r2dP)kLqUjj+|Dkb(Ce3$3u=hML3w^q@~j8&n1;38D&3<hqeZU~5YB8z%tMF6-{1&a-&j4YA{>qwSKDZ)uWO2r~V"
    "jaJ0pOE}$73c3(4J`_L;(bWn7i3%S2<!&lf=cZbV0;W|TXa=GI%Lf01+LcNgV^TebY^)(xilrbUBP5Cq*U1w-ntuQT@B38H0~|oT08gnh)+jG4opjb-6u|81>1)S3gb?Ugh-wUj<xErp(9bP8wj=Z+r4SIHbsEq>O4Lr9dltB2U}BRsWmvZ1L?oh1x{;iQ(S&6|4|u8&"
    "?$1&vzUvo)s9a_$hKgCu!A-%VmBqC(@(g^fTNbBJpU*S`DXbcIO`f01uAtu^3e*L>_BR?QnP1-UPy^5b)TG$r$nmOY&6juu9-30U#%rc^ii(Op<UxeM!X})ydap&NDgZAaw)}a8+tVvt3ZeFEJaEBI@(O!^DDUEYH2?|bxZE4^Q_yhya447EBoKfEk&;g1N*l3hirba1"
    "*F(m3Xzs9BI@IqtTx~!M<s-<<#LJE4L=VOQ-Q7)voHd0H1BP3gsW#34g*|itxVVK8!kxqoF97FI3&*Hk3gV58T?Z8`I_jmy{6^@ChmX;DYyne4TpnY_>}`I_gb?Ja1M*mC3ZaI;7x(4;KTW^_d_77arvs3x9j{sPZ1ckqfcHfq*MN@ePzs$K_Fd<o4+2VVFml<l^8rJ+"
    "!-=o&N?)3oQo;dGPXi*LfMI`vb|)cJIw>y>|KD$Sff!rWSa6a`a=ZZ+!TEoFe4FtTA5jdNoTi}7Ks!Ukz`22WM;~f)ujE>XfVeuNhh-apB6?3pPmw@)c5?Ghjpssun~pBE_L>_70X{TP0*=_G5D+br03rDh0I2Q@z@Q)wL@_n~Pz`m51~KC)twsd|0P;A%h)I1s-pkQ("
    "%z7z*9hz*x(c(b^sJSuxKoF-;DX{AiWi%s#Y>w4HEFgvpk9G*VFHX;!>+k^Y0QCP8%qNDK?0ad~>y>KLiRog_gE3St_E|s;*Hkp|rTU5Rs@sUW5xgfzlO<_Lfr_;RwS68s!~{dGuLsFwJG<sbq7|raKuYnVVW(N8=Hej;ttIlvhyd`__k*vyao8UGOKcodQRxfXG%JG&"
    "FVjqbJPj0K0Pyu?%a*_g_v;~r@)V#acDQ$>Idfv<9nH$3SgYtKAoTW`oyOq`Z%7<GH{1qaQ}6|#?<gP@rMU|<VG<w=zm)$?k@e1yK?gMB5KK7b1O6b9{0XiQbBGGS*#fc^k?$VpN>LD6Py>ui_{k7JYMQ3X9U$r3ASNhY*Ez*G2li_qC5y@l9SKB4ls+TxGb$r2YzHu@"
    "8p8p!QCvwtnb5FF{wBav1F;qomGJ#OYz5h&kn`gquniagJ59>BAG=vU#6X96LlX2D5UL+Z_!f-v5Fc<|n?qS>i_yK;N+k#KG9d^j`Y#6E2x>7^U4il#7aIx`JiqJZ>Xej;&Pa75h@uiE1QA0#CQ!I-EjHN;LoE)%@UUJ({eo}>bUtEN*BW468UjM6%3f=i+R*@!i6Ctx"
    "vLS%hYAr|%q#$6R{vzZd>m?{jB`HO3Gc}kAfFFq3Kt5EeIs`8-3L6KgJqN7JPZX&F5eXz#J`6NN;$~w{R6EHEkmSQzuuLKbhrj3xHU_z=J|!9-@F-Nd#YnIJ4${R3lnG&?2bhG6iSUPD@-j=$d13$%1_3G_%;=fLX4<gnjBTY10f;-Z`Zg1C6bp<VNtqC<?H_^WK0@TU"
    "hX4wOh3DNn49r9|J;#Z(=5IfD@f$@4B{u=uSPh5MVX^p$fa;0{)HDp@W(+E!1F$>fEMR~?V;m8>xZ^nq#ufzOf*q;K4ouO=m0X<+;#&$qR#E~;#Z(1AV}8?kyiEl4gMgHvWY!Wr7fuNRCTCzxazbka*Z_s|5B5aq7Eq;w2u22;Zec?jjILCaK+YUqK>$0^{|d1Ix}sDp"
    "og*WdSxDfp?wlB22x%h_CayDyVAK}~lp-}9k74H`mj(gabe`kbYLJGZ>>v3i$En#d=3s22bEdwS8$^k=B?_$=K=htP#f2=a4}p3I*n0FK#P9kd8Iwp!(FO=5B~Ahyv!rm8b66@WDxyX)P*jMUhHwO$19UcmU?R7diUcY*1%f#OuFt5I65zz3loG0FcLn0nC_p=dElA)M"
    "2*5q>s5-|yXN&(pUPH1$lZIgHm?jSc*Z9Y&5cGZ8?5b7l@!hUHCA(t3)~js1&ouSBU3zrs+dLr#U9RIgb`}sotE3!zMjrpTG~|ek{?L#&COZAB$}<`?DysTWJ#cf5`;B;Yo2KFA2Ra8>*|Al6Te&chKq$L}z<WKsY-Mw}nu&-<3MfiSs;j9tD$qY<@Ldbl?|czJ%&Sms"
    "F!lRBg&G%i(L09ESE~u&moyHH*t@WPXN$<N<h&A7mW&A_Hyv}Os`|1Jt?K7r5z|ZQHGHr_S&JFmdxvG<GiIi9dY{<LoK<oe$Yl2-2#B((>pDXK_x%BxRfAaPR(q2X!kp^tyo=!|=tNcdP}p8CDysb44_SQB9U_(bsu{jB2|V~m9Rh<95J0}u@Ir7qOkP>AaC<XLG>44F"
    "G{U%o2|Od5tLHr1m00)EtCZ{<CsI&QnvX8V!p`{I-X!)%Y~^y5Rac)(s;lo9X+#;7Rd?k}<`Z$|Jfv~pJ5kQSXz&E2OgZr2b(>pFmEsg}1~H1IvZ+;7@-^dsr`YS?<Kd#tR^VYQh4RH5b5BI`Nkovu(RAnT!2O-8$rZZy^y#*|^U+S8Hm*rFOf->H^}SrMmBTG|Q9bJG"
    "vDjg@>n5@-FS?&XW->#FgdFVT;G>+XtLQl$wCS07O<~v&$)%c;!YJ!qs8vyyA01V6O!+#7s6!zSBxhtvo~5H`LhV<CD!GMHuR8;j^FCSFG#WiKEt8Z4@4(MBRYg@*6;)MEz}JpdbUJ3E80MRkv?eg9s_%tT_R6mm!FH;v>VWC=`8jQ8R-C$Hh8I33#T0yli&MmDQch*m"
    "tj&~Us;&bygTvOC#@C8;Okq`36-SsHXNB0)zh1LWo*Js+F7)Z#JbB>xj&vaL^0KoXBAov>7}VaUD*4x^v8_`o;#<mSROeDvHAcvF@ot4SslS7qkuG^_vIq!PMGNYf7CBm#ooZ6G0{rbgjnuX+wz6GoB$74PXwa+h^8v~8Afp80GtGS80O%OPuV|`O;X8)lc^#n7JZbCk"
    ")m`P6WU5b5+w=A?fuWL0Og5MxlyZ0XVtX+1v~{-)TKi{|U9XaHrQ6Tkc)O=S%Qar9;g@Qu><4m_?Sfk2-w@^}cf54!ltBx`5={fSG#ikVpMN7TxZWr@cl%AH4dG?ePdR~F@hM3*Qj&3OF8M)JyD7o2yeh4eMcV)IcO+AV2@e~G^bi"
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
