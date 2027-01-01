# The robot's announcements

What the 360 S7 says, in all 198 announcements of the vendor's English, Chinese and German voice packages. This is the base for voices of our own (see robot-proxy in [`docs/README.md`](../../docs/README.md)).

| Kind | Meaning | For a new text |
| --- | --- | --- |
| status | tells what it is doing | free |
| hint | someone has to do something | must still say what to do |
| fault | something is broken or failed | must still say what is wrong |
| sound | no words | – |

- **–** means that the package has no such file. Only files of the German package can be replaced, so a "–" under German rules the file out for our own voice.
- **♪** is a sound, the same in all three: `Q001` a melody of 3.3 s, probably at startup, `Q100` a short chime.
- Chinese is the best guide to what a file is for: it has the most files, and the translations are sometimes wrong. `Q013` is about the way back to the dock, not about charging, and `Q031` is about the front bumper.
- The texts were transcribed by speech recognition and then corrected by sense. "(?)" marks the ones that stayed unclear.

## Sounds without words

| File | Kind | English text | Chinese text | Chinese, translated | German text |
| --- | --- | --- | --- | --- | --- |
| `Q001` | sound | ♪ | ♪ | ♪ | ♪ |
| `Q002` | sound | – | 啊哦。 | Uh-oh. | – |
| `Q100` | sound | ♪ | ♪ | ♪ | ♪ |

## Switching on and off, sleep

| File | Kind | English text | Chinese text | Chinese, translated | German text |
| --- | --- | --- | --- | --- | --- |
| `Q003` | status | Turned on. | 设备已启动，主人您好！ | Device started. Hello, master! | Eingeschaltet. |
| `Q091` | status | Turning on, please wait. | 主人稍等，我正在努力载入系统。 | One moment, master, I'm working hard to load the system. | Saugroboter startet. Bitte warten. |
| `Q101` | status | – | 我在努力载入系统，稍等一下。 | I'm working hard to load the system, one moment. | – |
| `Q006` | status | Initiating. | 开始干活了！ | Off to work! | Initialisiere. |
| `Q022` | status | Goodbye. | 主人，再见！ | Goodbye, master! | Auf Wiedersehen. |
| `Q170` | status | Enter sleep mode. Goodbye. | – | – | In den Schlafmodus gehen, auf Wiedersehen. |
| `Q043` | hint | Unable to turn off while on charging dock. | 在充电座上无法关机哦！ | I can't be switched off on the dock! | Auf der Ladestation kann ich nicht ausgeschaltet werden. |
| `Q174` | status | Restored to factory defaults. | 恢复出厂设置。 | Restoring factory settings. | Auf Werkseinstellung zurückgesetzt. |
| `Q175` | hint | Press and hold for 10 seconds to restore to factory defaults. | – | – | Drücken und 10 Sekunden lang halten, um die Werkseinstellungen wiederherzustellen. |
| `Q040` | fault | Malfunction. Please try to restart. | 出现异常，请主人重启试试。 | Something is wrong. Master, please try a restart. | Fehlfunktion, bitte neu starten und erneut versuchen. |
| `Q041` | fault | Something went wrong, please turn off and wait a while. | 我出故障了，关机休息一下。 | I've broken down. I'll switch off and rest a little. | Etwas ist schiefgelaufen, bitte ausschalten und eine Weile warten. |
| `Q056` | fault | – | 我出故障了，请主人根据APP提示帮助我。 | I've broken down. Master, please help me as the app says. | – |
| `Q084` | fault | Something went wrong. | 我脑子瓦特了。 | My brain is fried. | – |
| `Q099` | fault | – | 程序崩溃了。 | The program crashed. | – |
| `Q082` | fault | – | 温度异常，我自动关机冷静一下。 | Abnormal temperature. I'm switching off to cool down. | – |
| `Q370` | fault | Battery abnormal. Move the robot away from the dock, hold the power button to turn it off, and contact after-sales service. | 电池异常，请将主机搬离充电座，长按开关机键断电，及时联系售后进行处理。 | Battery abnormal. Please take the robot off the dock, hold the power button to switch it off and contact service soon. | Batteriefehler. Bitte entfernen Sie den Roboter von der Ladestation, drücken und halten Sie die Power-Taste, um den Roboter auszuschalten, und kontaktieren Sie den Kundendienst rechtzeitig. |
| `Q371` | fault | – | 主机异常，请将主机搬离充电座，长按开关机键断电，并及时拨打售后电话进行处理。 | Robot abnormal. Please take it off the dock, hold the power button to switch it off and call the service number soon. | – |

## Cleaning

| File | Kind | English text | Chinese text | Chinese, translated | German text |
| --- | --- | --- | --- | --- | --- |
| `Q009` | status | Okay, I'm going to clean here. | 好的，我去把这儿扫干净。 | Okay, I'll go and clean here. | Okay, ich werde hier reinigen. |
| `Q044` | status | Okay, I'm going to clean this area. | 好的，我去把这片区域扫干净。 | Okay, I'll go and clean this area. | Okay, ich werde diesen Bereich reinigen. |
| `Q046` | status | Okay, I'm going to clean there. | 好的，我去把那儿扫干净。 | Okay, I'll go and clean there. | Okay, ich werde dort reinigen. |
| `Q008` | status | Cleaning makes me happy. | 清扫使我快乐！ | Cleaning makes me happy! | Reinigen macht mich glücklich. |
| `Q007` | status | Take a break. | 休息一下。 | Taking a break. | Machen Sie eine Pause. |
| `Q083` | status | – | 休息一下。 | Taking a break. | – |
| `Q010` | status | Cleaning task completed. Going to charge. | 扫完了，充电去咯！ | Done cleaning, off to charge! | Reinigungsaufgabe abgeschlossen. Ich fahre zur Ladestation. |
| `Q063` | status | – | 主人，清扫完了！ | Master, the cleaning is done! | – |
| `Q093` | status | Customized cleaning. | 指定模式清扫中。 | Cleaning in the chosen mode. | Benutzerdefinierte Reinigung. |
| `Q076` | status | – | 主人，已为您更新清扫模式！ | Master, the cleaning mode is updated for you! | – |
| `Q055` | status | I'll come back later. | 主人，我一会儿再来。 | Master, I'll come back later. | Ich komme später wieder. |
| `Q058` | status | This door seems to be closed. | 啊哦，这扇门好像关上了！ | Uh-oh, this door seems to be closed! | Diese Tür scheint geschlossen zu sein. |
| `Q059` | hint | Please remove the surrounding obstacles. | 请主人帮忙移除周边障碍物。 | Master, please help and remove the obstacles around me. | Bitte entfernen Sie umgebende Hindernisse. |
| `Q126` | hint | Sorry, I cannot go to the area you specified. | 主人，指定区域无法到达。 | Master, I can't reach the chosen area. | Entschuldigung, ich kann den gewünschten Bereich nicht erreichen. |
| `Q127` | hint | Please restart away from the off-limit area. | 请远离禁区再启动。 | Please start me away from the no-go zone. | Bitte starten Sie erneut außerhalb der Sperrzone. |
| `Q077` | status | – | 土豪主人，家太大了，再买一台给我做个伴呀！ | Rich master, your home is too big. Buy another one to keep me company! | – |
| `Q060` | status | – | 主人，我很乖哦。 | Master, I'm being very good. | – |
| `Q098` | status | – | 别闹了，人家好累。 | Stop it, I'm so tired. | – |
| `Q205` | hint | – | 请先在APP上命名此房间，再让扫地机去清扫哦！ | Please name this room in the app before you let the robot clean it! | – |

## Schedules, quiet hours, alarm

| File | Kind | English text | Chinese text | Chinese, translated | German text |
| --- | --- | --- | --- | --- | --- |
| `Q047` | status | Scheduled cleaning time has arrived. Starting. | 定时清扫时间到，开始干活了！ | Time for the scheduled cleaning. Off to work! | Es ist Zeit, den Reinigungsplan abzuarbeiten. |
| `Q092` | status | Scheduled cleaning started. | 预约清扫时间到，开始干活了！ | Time for the booked cleaning. Off to work! | Start der geplanten Reinigung. |
| `Q095` | status | – | 已为主人设置预约计划。 | Master, the schedule is set for you. | – |
| `Q096` | status | – | 已为主人设置勿扰计划。 | Master, the quiet hours are set for you. | – |
| `Q106` | status | – | 定时时间到了。 | The set time has come. | – |
| `Q143` | status | It's time to get up. | 主人，该起床啦！ | Master, time to get up! | Es ist Zeit aufzustehen. |

## Battery and dock

| File | Kind | English text | Chinese text | Chinese, translated | German text |
| --- | --- | --- | --- | --- | --- |
| `Q011` | status | Low battery, going to charge. | 没电啦，充电去喽！ | Out of power, off to charge! | Niedriger Batteriestand, ich fahre zur Ladestation. |
| `Q097` | status | – | 我要回去补充能量了！ | I'm going back to refuel! | – |
| `Q012` | status | Beginning to charge. | 充电咯！ | Charging! | Beginn des Ladevorgangs. |
| `Q014` | status | Charging. | 啦啦啦啦，充电中！ | La la la la, charging! | Wird geladen. |
| `Q013` | status | Charging is paused. | 暂停回充。 | Return to the dock paused. | Der Ladevorgang wird pausiert. |
| `Q085` | status | – | 接着充电咯！ | Going on with charging! | – |
| `Q015` | status | – | 充好电啦！ | Fully charged! | – |
| `Q016` | status | Fully charged, resuming cleaning. | 充好电了，我接着干活去！ | Fully charged, back to work! | Voll aufgeladen, Reinigung wird fortgesetzt. |
| `Q121` | status | Charged, ready to resume cleaning. | 电量充足，继续清扫。 | Enough power, going on with the cleaning. | Aufgeladen, bereit die Reinigung fortzusetzen. |
| `Q017` | hint | Battery low, please try again. | 电量太低，稍等一下。 | Battery too low, please wait a little. | Niedriger Batteriestand, bitte versuchen Sie es später noch einmal. |
| `Q042` | hint | Battery low, please recharge. | 主人，我需要充电。 | Master, I need to charge. | Niedriger Batteriestand, bitte aufladen. |
| `Q061` | status | – | 主人，我回来了！ | Master, I'm back! | – |
| `Q088` | status | – | 我在找充电座，请主人等一下。 | I'm looking for the dock. Master, please wait. | – |
| `Q102` | status | – | 定位失败，开始寻找充电座。 | Locating failed, starting to look for the dock. | – |
| `Q183` | status | I'm lost, I will explore the current environment before docking. | 主人，我正在寻找回家的路。 | Master, I'm looking for the way home. | Ich weiß nicht mehr weiter, ich werde vor dem Andocken die aktuelle Umgebung erkunden. |
| `Q064` | hint | – | 咦，没有找到充电座哦！ | Huh, I didn't find the dock! | – |
| `Q039` | hint | Charging failed because the charging dock cannot be located. | 回充失败，请主人帮我放回充电座。 | Return to the dock failed. Master, please put me back on the dock. | Der Ladevorgang ist fehlgeschlagen. Ich konnte die Ladestation nicht finden. |
| `Q065` | hint | – | 请主人帮我放回充电座。 | Master, please put me back on the dock. | – |
| `Q118` | hint | Please remove obstacles around the charging dock. | 请清理充电座附近区域。 | Please clear the area around the dock. | Bitte entfernen Sie Hindernisse, die sich um die Ladestation befinden. |
| `Q119` | hint | Please wipe the front sensor so I can locate the charging dock. | 请擦拭回充传感器。 | Please wipe the docking sensor. | Bitte wischen Sie den frontalen Kollisionssensor ab. |
| `Q054` | hint | – | 主人，请擦一擦正前方红外传感器。 | Master, please wipe the infrared sensor at the front. | – |
| `Q128` | fault | The battery is damaged or not installed. | 电池受损，或者未安装电池。 | The battery is damaged or not installed. | Der Akku ist beschädigt oder nicht installiert. |
| `Q159` | fault | The charging function is faulty, please contact customer service. | 充电出了点小问题，请联系客服解决。 | Charging has a little problem. Please contact service. | Die Ladefunktion ist fehlerhaft. Bitte wenden Sie sich an den Kundendienst. |
| `Q168` | hint | The device is charging. Please place it in the specified area and then start cleaning. | – | – | Das Gerät wird aufgeladen. Bitte stellen Sie es in den gewünschten Bereich und beginnen Sie dann mit der Reinigung. |
| `Q171` | hint | Please remove the charging plug from the main unit before operating. | – | – | Bitte ziehen Sie vor dem Betrieb den Ladestecker aus dem Hauptgerät. |

## Map and position

| File | Kind | English text | Chinese text | Chinese, translated | German text |
| --- | --- | --- | --- | --- | --- |
| `Q048` | status | – | 等一下，我先定个位。 | Wait, I need to find out where I am first. | – |
| `Q049` | status | – | 等一下，我重新定个位。 | Wait, I'm finding out again where I am. | – |
| `Q144` | status | Location setting. | 定位中。 | Locating. | Standorteinstellungen. |
| `Q145` | status | Location setting successful. | 定位成功。 | Located. | Standorteinstellungen festgelegt. |
| `Q051` | status | – | 定位成功！ | Located! | – |
| `Q050` | status | – | 定位失败，重新建个图。 | Locating failed, making a new map. | – |
| `Q052` | status | – | 定位失败，回去充电了。 | Locating failed, going back to charge. | – |
| `Q023` | status | Map data invalid, planning route again. | 重新定位，我再想想怎么走。 | Locating again. Let me think about which way to go. | Kartenfehler, die Route wird erneut geplant. |
| `Q072` | fault | Location settings failed, unable to clean. | 定位失败，扫不了了。 | Locating failed, I can't clean. | Position konnte nicht bestimmt werden, Reinigung nicht möglich. |
| `Q073` | fault | Location settings failed, unable to find charging dock. | 定位失败，找不到充电的路。 | Locating failed, I can't find the way to the dock. | Position konnte nicht bestimmt werden und die Ladestation nicht gefunden werden. |
| `Q104` | fault | Location settings failed, cleaning tasks suspended. | 重定位失败，清扫任务已暂停。 | Locating again failed, the cleaning is paused. | Position konnte nicht bestimmt werden, Reinigungsaufgabe wird ausgesetzt. |
| `Q195` | status | – | 开始建图啦！ | Starting a map! | – |
| `Q181` | status | New environment found. Start to create the map. | 发现新的环境，开始建图。 | New surroundings found, starting a map. | Neuen Reinigungsbereich erfasst. Beginnen Sie mit der Kartenherstellung. |
| `Q179` | status | Exploring the room environment. | 开始探索房间环境。 | Starting to explore the rooms. | Erkunden der Raumumgebung. |
| `Q182` | status | Exploring the room environment, please wait. | 正在探索房间环境，请稍等。 | Exploring the rooms, one moment please. | Erkunden der Raumumgebung, bitte warten. |
| `Q086` | status | – | 我在扫描地图，请主人等一下。 | I'm scanning the map. Master, please wait. | – |
| `Q087` | status | – | 我在规划路径，请主人等一下。 | I'm planning my way. Master, please wait. | – |
| `Q180` | hint | Switched to the current map, reset the cleaning area. | 已为您切换当前地图，请重新设置清扫区域。 | Changed to the current map for you. Please set the cleaning area again. | Auf die aktuelle Karte gewechselt, den Reinigungsbereich neu einstellen. |

## Stuck or standing badly

| File | Kind | English text | Chinese text | Chinese, translated | German text |
| --- | --- | --- | --- | --- | --- |
| `Q034` | hint | I'm stuck. Restart me somewhere else. | 我被困住了，主人救救我！ | I'm trapped. Master, rescue me! | Ich stecke fest, bitte starten Sie mich erneut von einer anderen Position. |
| `Q031` | hint | I'm stuck. Restart me somewhere else. | 哦哦，前端防撞栏卡住了！ | Oh no, the front bumper is stuck! | Ich stecke fest. Bitte starten Sie mich erneut von einer anderen Position. |
| `Q089` | status | The robot is stuck and is trying to get away. | 哦哦，我被困住了，启动自我救赎模式。 | Oh no, I'm trapped. Starting self-rescue mode. | Der Saugroboter steckt fest und versucht sich zu befreien. |
| `Q090` | status | Path is blocked, trying other paths. | 啊哦，通道被挡，我再尝试别的路。 | Uh-oh, the way is blocked. I'll try another one. | Der Durchgang ist blockiert. Versuche einen anderen Weg. |
| `Q053` | status | – | 啊哦，机器好像在打滑啊。 | Uh-oh, I seem to be slipping. | – |
| `Q026` | hint | Please restart me somewhere else. | 主人，我需要换个位置才能启动。 | Master, I can only start in a different place. | Bitte starten Sie mich erneut von einer anderen Position aus. |
| `Q081` | hint | Please restart me in a new place. | 把我换个位置，再重启。 | Move me to a different place, then restart. | Bitte starten Sie mich erneut an einem anderen Ort. |
| `Q035` | hint | Floor uneven. Please restart me on an even surface. | 歪了歪了，主人快帮我摆正！ | I'm crooked! Master, quickly put me straight! | Unebener Untergrund, bitte starten Sie mich erneut auf ebenem Boden. |
| `Q125` | hint | Please put me back on the floor, then restart. | 离地状态，请把我放回地面后再启动。 | I'm off the floor. Please put me back down before you start. | Bitte stellen Sie mich wieder auf den Boden und starten Sie dann erneut. |

## Dust box

| File | Kind | English text | Chinese text | Chinese, translated | German text |
| --- | --- | --- | --- | --- | --- |
| `Q020` | status | Dust bin removed. | 尘盒不见了！ | The dust box is gone! | Der Staubbehälter wurde entfernt. |
| `Q021` | status | Dust bin returned. | 尘盒回来了！ | The dust box is back! | Der Staubbehälter wurde eingesetzt. |
| `Q024` | hint | Dust bin missing. | 呃……尘盒好像不见了。 | Er … the dust box seems to be missing. | Der Staubbehälter fehlt. |
| `Q032` | hint | The dust bin is full. Please clear the dust bin and filter. | 主人，尘盒已满，请清理尘盒和滤网。 | Master, the dust box is full. Please clean the dust box and the filter. | Der Staubbehälter ist voll. Bitte leeren Sie diesen und reinigen den Filter. |
| `Q033` | hint | Please clean the dust bin and the filter surface. | 请主人清理下取出的尘盒和滤网表面哦！ | Master, please clean the dust box you took out and the surface of the filter! | Bitte reinigen Sie den Staubbehälter und den Filter. |
| `Q116` | hint | Please clean the dust bin. | 长时间未清理尘盒，建议清理尘盒。 (?) | The dust box has not been cleaned for a long time. Better clean it. | Bitte leeren Sie den Staubbehälter. |
| `Q057` | hint | – | 呃……尘盒滤网好像堵塞或者没放正。 | Er … the dust box filter seems to be clogged or not seated properly. | – |

## Brushes, wheels, fan

| File | Kind | English text | Chinese text | Chinese, translated | German text |
| --- | --- | --- | --- | --- | --- |
| `Q036` | hint | Driving wheel seems to be stuck. Please help me. | 啊哦，主轮好像卡住了，快来帮助我！ | Uh-oh, the main wheel seems to be stuck. Come and help me! | Das Antriebsrad scheint blockiert zu sein. Bitte helft mir. |
| `Q037` | hint | Main brush seems to be stuck. Please help me. | 哦哦，主刷好像卡住了，快来帮助我！ | Oh no, the main brush seems to be stuck. Come and help me! | Die Zentralbürste scheint blockiert zu sein. Bitte helft mir. |
| `Q038` | hint | Side brush seems to be stuck. Please help me. | 哦哦，边刷好像卡住了，快来帮助我！ | Oh no, the side brush seems to be stuck. Come and help me! | Die Seitenbürste scheint blockiert zu sein. Bitte helft mir. |
| `Q066` | fault | Fan isn't working properly. | 哦哦，风机好像出了问题。 | Oh no, something seems to be wrong with the fan. | Lüfter funktioniert nicht ordnungsgemäß. |
| `Q153` | fault | The motor on the left wheel is faulty, please contact customer service. | 左轮马达出了点小问题，请联系客服解决。 | The motor of the left wheel has a little problem. Please contact service. | Der Antriebsmotor am linken Rad ist defekt. Bitte wenden Sie sich an den Kundendienst. |
| `Q154` | fault | The motor on the right wheel is faulty. Please contact customer service. | 右轮马达出了点小问题，请联系客服解决。 | The motor of the right wheel has a little problem. Please contact service. | Der Antriebsmotor am rechten Rad ist defekt. Bitte wenden Sie sich an den Kundendienst. |
| `Q155` | fault | The motor on the side brush is faulty, please contact customer service. | 边刷马达出了点小问题，请联系客服解决。 | The motor of the side brush has a little problem. Please contact service. | Der Antriebsmotor der Seitenbürste ist defekt. Bitte wenden Sie sich an den Kundendienst. |
| `Q156` | fault | The motor on the middle brush is faulty. Please contact customer service. | 中扫马达出了点小问题，请联系客服解决。 | The motor of the middle brush has a little problem. Please contact service. | Der Antriebsmotor der Zentralbürste ist defekt. Bitte wenden Sie sich an den Kundendienst. |
| `Q157` | fault | The motor on the fan is faulty, please contact customer service. | 风机马达出了点小问题，请联系客服解决。 | The motor of the fan has a little problem. Please contact service. | Der Motor des Lüfters ist defekt. Bitte wenden Sie sich an den Kundendienst. |
| `Q130` | hint | Please take off the anti-collision bar. | 请取下扫地机上边的防撞条。 | Please take off the protective strip on the robot. | Bitte entfernen Sie den frontalen Bumper. |
| `Q160` | hint | Please turn on the switch on the bottom and then proceed with your operations. | – | – | – |
| `Q169` | hint | Please turn on the switch on the side and then continue with the operation. | 主人，请先将我侧面的开关打开后再进行操作。 | Master, please switch on the switch at my side first. | Bitte schalten Sie den seitlichen Schalter ein und fahren Sie fort. |

## Sensors and radar

| File | Kind | English text | Chinese text | Chinese, translated | German text |
| --- | --- | --- | --- | --- | --- |
| `Q025` | hint | The top radar seems to be blocked. | 哦哦，顶部雷达好像被挡住了。 | Oh no, the top radar seems to be covered. | Mein Radar scheint blockiert zu sein. |
| `Q120` | hint | Please make sure the top radar is not blocked. | 请确认顶部雷达盖没有被压住。 | Please make sure that nothing presses on the cover of the top radar. | Bitte stellen Sie sicher, dass das obere Radar nicht blockiert ist. |
| `Q133` | hint | Please check if the top radar is blocked. | 主人，请检查顶部雷达有没有被遮挡。 | Master, please check whether the top radar is covered. | Bitte überprüfen Sie, ob das obere Radar blockiert ist. |
| `Q131` | hint | Please check if the top radar is rotating. If it is stuck, please clean any foreign substances. | 主人，请检查顶部雷达是否在转动。如果被卡住，请清理异物。 | Master, please check whether the top radar turns. If it is stuck, please remove what blocks it. | Bitte überprüfen Sie, ob sich das obere Radar dreht. Wenn es festsitzt, entfernen Sie bitte alle Fremdstoffe. |
| `Q030` | hint | Please wipe the top radar cover and restart me somewhere else. | 主人，请擦一擦顶部雷达外罩。 | Master, please wipe the cover of the top radar. | Bitte reinigen Sie das obere Radar und starten Sie mich erneut von einer anderen Position. |
| `Q135` | hint | Radar cover is stuck. Please help. | 主人，顶部雷达盖被卡住了，快来帮帮我！ | Master, the cover of the top radar is stuck. Come and help me! | Radarabdeckung steckt fest, bitte helft mir. |
| `Q132` | fault | Radar has no data. Please contact after-sales service. | 主人，雷达无数据，请联系售后解决。 | Master, the radar sends no data. Please contact service. | Radar empfängt keine Daten. Bitte wenden Sie sich an den Kundendienst. |
| `Q134` | fault | Radar abnormal. Please contact after-sales service. | 主人，雷达异常，请联系售后解决。 | Master, the radar is abnormal. Please contact service. | Ungewöhnliche Funktion des Radars. Bitte wenden Sie sich an den Kundendienst. |
| `Q027` | hint | Please wipe the bottom anti-drop sensor and restart me somewhere else. | 主人，请擦一擦底部防坠传感器。 | Master, please wipe the drop sensors at the bottom. | Bitte reinigen Sie die unten liegenden Fallschutzsensoren und starten Sie mich erneut von einer anderen Position. |
| `Q117` | hint | Please wipe the bottom anti-drop sensor and restart me in a safe place. | 请擦拭悬崖传感器，并远离危险区域后启动。 | Please wipe the cliff sensors and start me away from the dangerous area. | Bitte reinigen Sie die unten liegenden Fallschutzsensoren und starten Sie mich erneut an einem sicheren Ort. |
| `Q028` | hint | Please wipe the front anti-collision sensor and restart me somewhere else. | 主人，请擦一擦正前方防撞传感器。 | Master, please wipe the collision sensor at the front. | Bitte reinigen Sie den frontalen Kollisionssensor und starten Sie mich erneut von einer anderen Position. |
| `Q029` | hint | Please wipe the right side wall sensor and restart me somewhere else. | 主人，请擦一擦右侧沿墙传感器。 | Master, please wipe the wall sensor on the right. | Bitte reinigen Sie den rechten Seitensensor und starten Sie mich erneut von einer anderen Position. |
| `Q176` | hint | The side obstacle avoidance radar is abnormal. Check whether it is blocked. | 主人，请检查左侧雷达有没有被遮挡。 | Master, please check whether the left radar is covered. | Das Radar zur Seitenhindernisvermeidung funktioniert anormal. Prüfen Sie bitte, ob es gesperrt ist. |
| `Q177` | hint | The front obstacle avoidance radar is abnormal. Check whether it is blocked. | 主人，请检查前向雷达有没有被遮挡。 | Master, please check whether the front radar is covered. | Das vordere Radar zur Hindernisvermeidung funktioniert anormal. Prüfen Sie bitte, ob es gesperrt ist. |
| `Q178` | hint | The carpet detection sensor is abnormal. Check whether it is blocked. | 主人，请检查底部地毯传感器有没有被遮挡。 | Master, please check whether the carpet sensor at the bottom is covered. | Der Teppicherkennungssensor funktioniert anormal. Prüfen Sie bitte, ob er gesperrt ist. |

## Mopping

| File | Kind | English text | Chinese text | Chinese, translated | German text |
| --- | --- | --- | --- | --- | --- |
| `Q074` | status | Water tank has been removed. | 水箱不见了！ | The water tank is gone! | Der Wassertank wurde entfernt. |
| `Q075` | status | Water tank has been put back. | 水箱回来了！ | The water tank is back! | Der Wassertank wurde eingesetzt. |
| `Q110` | status | Entering mopping mode. | 进入拖地模式。 | Entering mopping mode. | Wechsel in den Wischmodus. |
| `Q148` | status | Start mopping. | 开始拖地啦！ | Starting to mop! | Wischen wird gestartet. |
| `Q149` | status | Continue mopping. | 继续拖地。 | Going on with mopping. | Wischen wird fortgesetzt. |
| `Q150` | status | Mopping completed, going to charge. | 拖地已完成，充电去了。 | Mopping done, off to charge. | Wischen abgeschlossen, ich fahre zur Ladestation. |
| `Q184` | status | Start mopping. I will not clean the carpet area. | 进入拖地模式，将不会清扫地毯。 | Entering mopping mode, carpets won't be cleaned. | Mit dem Wischen beginnen. Ich werde den Teppichbereich nicht reinigen. |
| `Q111` | status | Water tank has been removed. Exiting mopping mode. | 拖布支架被移除，退出拖地模式。 | The mop holder was removed, leaving mopping mode. | Der Wassertank wurde entfernt, Wischmodus wird beendet. |
| `Q151` | hint | Mopping mode, suction power cannot be adjusted. | 拖地模式不可调节档位。 | The level can't be changed in mopping mode. | Wischmodus, die Saugleistung kann nicht verändert werden. |
| `Q112` | hint | Please put the water tank back and restart. | 请放回水箱后再启动清扫。 | Please put the water tank back before you start cleaning. | Bitte Wassertank wieder einsetzen und erneut starten. |
| `Q113` | hint | Water insufficient. Please fill the water tank. | 水量不足，请加水。 | Not enough water, please refill. | Wasserfüllstand niedrig, bitte Wassertank auffüllen. |
| `Q185` | hint | Carpets detected. Remove a mopping pad bracket and clean. | 检测到地毯，请移除拖布支架后进行清扫。 | Carpet found. Please remove the mop holder before cleaning. | Teppich erkannt. Wischkissenhalterung entfernen und reinigen. |
| `Q202` | hint | – | 请安装拖布支架，再让扫地机去拖地哦！ | Please put on the mop holder before you let the robot mop! | – |
| `Q204` | hint | – | 请取下拖布支架，让扫地机去扫地哦！ | Please take off the mop holder and let the robot vacuum! | – |
| `Q129` | fault | The water pump is stuck, unable to continue mopping. Please contact after-sales service. | 水泵堵转，无法继续拖地，请联系售后。 | The water pump is blocked, I can't go on mopping. Please contact service. | Der Boden kann nicht weiter gewischt werden, da die Wasserpumpe blockiert ist. Bitte wenden Sie sich an den Kundendienst. |
| `Q158` | fault | The motor on the water pump is faulty. Please contact customer service. | 水泵马达出了点小问题，请联系客服解决。 | The motor of the water pump has a little problem. Please contact service. | Der Motor der Wasserpumpe ist defekt. Bitte wenden Sie sich an den Kundendienst. |
| `Q152` | fault | The vibration motor on the water tank is faulty. | – | – | – |

## Suction and water levels

| File | Kind | English text | Chinese text | Chinese, translated | German text |
| --- | --- | --- | --- | --- | --- |
| `Q161` | status | Quiet level. | – | – | Leises Level. |
| `Q162` | status | Standard level. | – | – | Standardlevel. |
| `Q163` | status | Power level. | – | – | Power-Level. |
| `Q164` | status | Max Level. | – | – | Max-Level. |
| `Q189` | status | Quiet mode. | – | – | Geräuscharmer Modus. |
| `Q190` | status | Standard mode. | – | – | Standardmodus. |
| `Q191` | status | Powerful mode. | – | – | Leistungsstarker Modus. |
| `Q192` | status | Max mode. | – | – | Max-Modus. |
| `Q165` | status | Low water level. | – | – | Niedriger Wasserstand. |
| `Q166` | status | Medium water level. | – | – | Mittlerer Wasserstand. |
| `Q167` | status | High water level. | – | – | Hoher Wasserstand. |
| `Q186` | status | Low water spray. | – | – | Niedriger Wassersprühstrahl. |
| `Q187` | status | Medium water spray. | – | – | Mittlerer Wassersprühstrahl. |
| `Q188` | status | High Water Spray. | – | – | Hoher Wassersprühstrahl. |

## Page, app and remote control

| File | Kind | English text | Chinese text | Chinese, translated | German text |
| --- | --- | --- | --- | --- | --- |
| `Q045` | status | I'm here. | 主人，我在这里！ | Master, I'm here! | Hier bin ich. |
| `Q114` | status | The remote control is on. | 开始遥控清扫。 | Starting remote-controlled cleaning. | Fernsteuerung eingeschaltet. |
| `Q115` | status | The remote control is off. | 退出遥控清扫。 | Leaving remote-controlled cleaning. | Fernsteuerung ausgeschaltet. |
| `Q141` | status | Remote control matched. | 遥控器配对成功！ | Remote control paired! | Fernsteuerung gekoppelt. |
| `Q142` | status | Remote control unbound. | 遥控器解绑成功！ | Remote control unpaired! | Fernsteuerung entkoppelt. |
| `Q107` | status | Volume set. | 音量设置成功！ | Volume set! | Lautstärke eingestellt. |
| `Q146` | status | Sound on. | 声音已开启。 | Sound is on. | Ton an. |
| `Q147` | status | Sound off. | 声音已关闭。 | Sound is off. | Ton aus. |
| `Q062` | status | – | OK，设置完成！ | OK, setting saved! | – |
| `Q094` | status | Regional settings set. | 区域设置成功。 (?) | Area set. | Regionale Einstellung festgelegt. |
| `Q080` | hint | – | 主人，再试一下哦！ | Master, try again! | – |
| `Q194` | status | Obtaining logs. | 开始获取日志。 | Starting to collect logs. | Protokolle abrufen. |
| `Q068` | status | – | 检测通过。 | Test passed. | – |
| `Q069` | fault | – | 检测失败。 | Test failed. | – |

## Wi-Fi and account

| File | Kind | English text | Chinese text | Chinese, translated | German text |
| --- | --- | --- | --- | --- | --- |
| `Q193` | status | Device started and entered network configuration mode. | 设备已启动，进入配网模式。 | Device started, entering Wi-Fi setup. | Gerät gestartet und den Netzwerkkonfigurationsmodus aufgerufen. |
| `Q005` | hint | Wi-Fi reset. Follow the instructions in the app to connect the robot to your phone. | WiFi已重置，请主人根据APP提示连接网络。 | Wi-Fi was reset. Master, please connect to the network as the app says. | WLAN wurde zurückgesetzt. Befolgen Sie die Anweisung in der App, um den Saugroboter mit Ihrem Telefon zu verbinden. |
| `Q201` | hint | – | 已连接扫地机WiFi，请返回APP继续操作。 | Connected to the robot's Wi-Fi. Please go back to the app. | – |
| `Q079` | status | Starting to connect. | 设备开始绑定。 | The device starts linking. | Verbindung wird hergestellt. |
| `Q004` | status | Connected. | 联网成功，主人有什么吩咐？ | Connected. What can I do for you, master? | Verbunden. |
| `Q140` | status | Not operated for a long time. Exiting network setup mode. | 长时间未操作，退出配网模式。 | Nothing done for a long time, leaving Wi-Fi setup. | Über einen längeren Zeitraum nicht betriebsbereit, Betriebsmodus verlassen. |
| `Q103` | fault | The password is incorrect. Please reset Wi-Fi and enter the correct password. | 输入的密码错误，请再次重置WiFi并输入正确的密码。 | The password is wrong. Please reset the Wi-Fi again and enter the right one. | Das Passwort ist falsch. Bitte setzen Sie das WLAN zurück und geben Sie das richtige Passwort ein. |
| `Q139` | fault | Account and password information not received. Please try again. | 联网失败，扫地机未接收到您输入的账号密码，请重新尝试。 | Connecting failed. The robot did not receive the account and password you entered. Please try again. | Benutzer- und Passwortinformationen nicht erhalten. Versuchen Sie es erneut. |
| `Q078` | fault | Linking failed. Please try again. | 绑定用户失败，请重试。 | Linking the user failed, please try again. | – |
| `Q136` | fault | Failed to connect to router. | 联网失败！未成功连接到路由器，1001。 | Connecting failed! No connection to the router, 1001. | Verbindungsherstellung zum Router fehlgeschlagen. |
| `Q137` | fault | Failed to connect to cloud server. | 联网失败！未成功连接到云端服务器，1002。 | Connecting failed! No connection to the cloud server, 1002. | Verbindung zum Cloudserver fehlgeschlagen. |
| `Q138` | fault | Failed to connect to the local network. | 联网失败！未成功连接到当地运营商网络，1003。 | Connecting failed! No connection to the local provider's network, 1003. | Verbindung zum lokalen Netzwerk fehlgeschlagen. |
| `Q172` | fault | Failed to access the internet, DNS resolution failed. E005. | – | – | Internetzugang fehlgeschlagen, DNS-Auflösung fehlgeschlagen. E005. |
| `Q173` | fault | Failed to access the internet, certificate verification failed. E006. | – | – | Internetzugang fehlgeschlagen, Zertifikatsprüfung fehlgeschlagen. E006. |

## Firmware

| File | Kind | English text | Chinese text | Chinese, translated | German text |
| --- | --- | --- | --- | --- | --- |
| `Q018` | status | Starting firmware upgrade. | 开始升级固件。 | Starting the firmware upgrade. | Firmware-Aktualisierung wird gestartet. |
| `Q067` | status | – | 固件升级中，请勿操作。 | Firmware upgrade running, please don't touch anything. | – |
| `Q123` | status | Please do not use while upgrading. | 升级中，请勿操作。 | Upgrading, please don't touch anything. | Den Saugroboter während der Aktualisierung nicht verwenden. |
| `Q019` | status | Firmware upgraded. | 主人，固件升级好了！ | Master, the firmware is upgraded! | Firmware wurde aktualisiert. |
| `Q070` | fault | The firmware upgrade failed. | 哦哦，固件升级失败了！ | Oh no, the firmware upgrade failed! | Firmware-Aktualisierung fehlgeschlagen. |
| `Q124` | hint | Please upgrade the firmware again. | 请重新升级固件。 | Please upgrade the firmware again. | Bitte aktualisieren Sie die Firmware erneut. |
| `Q071` | hint | – | 请把我放在充电座上，再升级。 | Please put me on the dock, then upgrade. | – |
| `Q122` | hint | Please put me back in the charging dock and check that the battery level is above 20% before upgrading. | 请将主机放到充电座充电，并确保电量大于20%再升级。 | Please put the robot on the dock and make sure that it has more than 20 % charge before the upgrade. | Bitte setzen Sie mich zurück in die Ladestation und überprüfen Sie vor dem Upgrade, dass der Akkuladestand über 20 % liegt. |

## What Baozi says

Our cat voice, 89 files in `files/cat.tar.gz`. Each starts with a "Miau!"; all others stay the vendor's German ones.

| File | Baozi says |
| --- | --- |
| `Q003` | Guten Morgen! Wo ist mein Futter? |
| `Q004` | Verbunden! Ich kann dich hören. |
| `Q006` | Moment, ich strecke mich noch kurz. |
| `Q007` | Katzenpause! |
| `Q008` | Putzen macht mich glücklich! |
| `Q009` | Okay, ich putze hier. |
| `Q010` | Alle Staubmäuse gefangen! Ich geh in mein Körbchen. |
| `Q011` | Mein Akku ist müde. Ich gehe jetzt in mein Körbchen. |
| `Q012` | Oh, das tut gut! Ich schnurre gleich. |
| `Q013` | Moment, ich gehe noch nicht in mein Körbchen. |
| `Q014` | Ich lade auf. Bitte nicht stören. |
| `Q016` | Ich bin wieder satt! Weiter geht die Jagd. |
| `Q017` | Mein Akku ist leer. Versuch es später noch einmal. |
| `Q020` | Wo ist mein Staubbehälter hin? |
| `Q021` | Mein Staubbehälter ist wieder da. Vielen Dank! |
| `Q022` | Ich lege mich jetzt schlafen. Gute Nacht! |
| `Q024` | Wo ist denn mein Staubbehälter? |
| `Q026` | Bitte setz mich woanders hin und starte mich neu. |
| `Q031` | Ich stecke fest! Dosenöffner, hilf mir! |
| `Q032` | Ich bin pappsatt! Bitte leere meinen Staubbehälter. |
| `Q033` | Bitte reinige meinen Staubbehälter und den Filter. |
| `Q034` | Ich stecke fest! Kannst du mir helfen? |
| `Q036` | Mein Rad klemmt. Bitte hilf mir! |
| `Q037` | Ich hab ein Haarknäuel! Schau mal nach meiner Hauptbürste. |
| `Q038` | Meine Seitenbürste klemmt. Bitte hilf mir! |
| `Q039` | Wer hat mein Körbchen versteckt? |
| `Q042` | Ich brauche Strom! Mein Akku ist leer. |
| `Q043` | In meinem Körbchen kann ich mich nicht ausschalten. |
| `Q044` | Okay, ich putze diesen Bereich. |
| `Q045` | Hier bin ich, mein Süßer! |
| `Q046` | Okay, ich putze dort. |
| `Q047` | Zeit für meinen Rundgang durchs Revier. |
| `Q055` | Ich komme später wieder. |
| `Q058` | Die Tür ist zu. Unerhört! Mach sofort auf! |
| `Q059` | Hier liegt zu viel herum. Räum bitte auf! |
| `Q072` | Ich weiß nicht, wo ich bin. So kann ich nicht putzen. |
| `Q073` | Ich habe mich verlaufen und finde mein Körbchen nicht. |
| `Q074` | Wo ist mein Wassertank hin? |
| `Q075` | Mein Wassertank ist wieder da. Vielen Dank! |
| `Q079` | Ich verbinde mich. Einen Moment! |
| `Q081` | Bitte setz mich woanders hin und starte mich neu. |
| `Q089` | Ich stecke fest. Ich versuche, hier raus zu kommen. |
| `Q090` | Hier komme ich nicht durch. Ich suche einen anderen Weg. |
| `Q091` | Ich werde gerade wach. Bitte warte kurz. |
| `Q092` | Zeit zum Putzen! Die Jagd beginnt. |
| `Q093` | Ich putze heute nach deinen Wünschen. |
| `Q104` | Ich weiß nicht, wo ich bin. So kann ich nicht putzen. |
| `Q107` | Ist das laut genug? |
| `Q110` | Jetzt kommt das Wasser. Ich mag kein Wasser! |
| `Q111` | Mein Wassertank ist weg. Dann putze ich ohne Wasser. |
| `Q112` | Bitte setz meinen Wassertank ein und starte mich neu. |
| `Q113` | Ich habe Durst! Bitte fülle meinen Wassertank auf. |
| `Q114` | Du steuerst mich jetzt. Sei lieb zu mir! |
| `Q115` | Ich laufe wieder alleine. |
| `Q116` | Bitte leere meinen Staubbehälter. |
| `Q118` | Bitte mach den Platz vor meinem Körbchen frei. |
| `Q121` | Ich bin wieder satt. Weiter geht es! |
| `Q125` | Bitte stell mich auf den Boden und starte mich neu. |
| `Q126` | Da komme ich leider nicht hin. |
| `Q127` | Hier darf ich nicht hin. Bitte starte mich woanders. |
| `Q141` | Ich höre jetzt auf deine Fernbedienung. |
| `Q142` | Ich höre nicht mehr auf deine Fernbedienung. |
| `Q143` | Aufstehen! Ich habe Hunger! |
| `Q146` | Ich darf wieder reden! |
| `Q147` | Na gut, ich bin still. |
| `Q148` | Jetzt wird der Boden nass! Ich mag kein Wasser. |
| `Q149` | Weiter geht es mit dem Wasser. |
| `Q150` | Fertig gewischt! Ich gehe jetzt in mein Körbchen. |
| `Q161` | Ich schleiche ganz leise. |
| `Q162` | Ganz normale Kraft. |
| `Q163` | Jetzt mit mehr Kraft! |
| `Q164` | Jetzt mit voller Kraft! |
| `Q165` | Nur ein bisschen Wasser. |
| `Q166` | Nicht zu viel Wasser. |
| `Q167` | Ganz viel Wasser! |
| `Q170` | Ich gehe jetzt schlafen. Gute Nacht! |
| `Q179` | Ich erkunde mein Revier. |
| `Q181` | Ich erkunde mein Revier. |
| `Q182` | Ich erkunde mein Revier. Bitte warte kurz. |
| `Q183` | Ich habe mich verlaufen. Ich sehe mich erst einmal um. |
| `Q184` | Jetzt wird der Boden nass. Aber nicht der Teppich! |
| `Q185` | Hier liegt ein Teppich. Bitte nimm die Wischplatte ab. |
| `Q186` | Nur ein bisschen Wasser. |
| `Q187` | Nicht zu viel Wasser. |
| `Q188` | Ganz viel Wasser! |
| `Q189` | Ich schleiche ganz leise. |
| `Q190` | Ganz normale Kraft. |
| `Q191` | Jetzt mit mehr Kraft! |
| `Q192` | Jetzt mit voller Kraft! |
