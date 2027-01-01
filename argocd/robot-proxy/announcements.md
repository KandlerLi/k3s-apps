# The robot's announcements

Every announcement of the 360 S7's voice packages and what it is for, as a base for voices of our own (see robot-proxy in [`docs/README.md`](../../docs/README.md)). 198 in all: the German package has 150, the English one 154, the Chinese one 176.

- **Used for** comes from comparing the Chinese and the English package. Chinese seems to be the original: it has the most announcements and is more precise. Where the two disagree, the table says so. They were transcribed by speech recognition, and when exactly the robot plays each file is mostly not proven.
- **Kind:** *status* only tells something, so a voice is free in what it says. *hint* asks someone to do something and *fault* reports a defect: there the text must keep what stands under **Must say**. *sound* has no words.
- **English package:** empty if the file is missing there or has no words.
- **Baozi says:** our cat voice in `files/cat.tar.gz`, 89 files, each starting with a "Miau!". Empty: the vendor's German announcement stays.

A voice of our own can only replace files that the German package has; the proxy refuses others. Whether the robot plays files that its package lacks is unknown.

## Sounds without words

| File | Kind | Used for | Must say | English package | Baozi says |
| --- | --- | --- | --- | --- | --- |
| `Q001` | sound | Melody of 3.3 s, the same in every language; probably played when switching on |  |  |  |
| `Q002` | sound | "Uh-oh", when something goes wrong |  |  | *not in the German package* |
| `Q100` | sound | Short chime of 1.5 s, the same in every language |  |  |  |

## Switching on and off, sleep

| File | Kind | Used for | Must say | English package | Baozi says |
| --- | --- | --- | --- | --- | --- |
| `Q003` | status | Switched on. Chinese adds "Hello, master" |  | Turned on | Guten Morgen! Wo ist mein Futter? |
| `Q091` | status | Starting up, the system is still loading | wait | Turning on, please wait | Ich werde gerade wach. Bitte warte kurz. |
| `Q101` | status | Still loading the system | wait |  | *not in the German package* |
| `Q006` | status | Starting to work. English and German only say "initiating", Chinese "off to work" |  | Initiating | Moment, ich strecke mich noch kurz. |
| `Q022` | status | Goodbye, when switching off |  | Goodbye | Ich lege mich jetzt schlafen. Gute Nacht! |
| `Q170` | status | Going to sleep |  | Enter sleep mode. Goodbye | Ich gehe jetzt schlafen. Gute Nacht! |
| `Q043` | hint | Cannot be switched off while on the dock | not on the dock | Unable to turn off while on charging dock | In meinem Körbchen kann ich mich nicht ausschalten. |
| `Q174` | status | Reset to factory settings is done |  | Restored to factory defaults |  |
| `Q175` | hint | How to reset to factory settings | hold for 10 seconds | Press and hold for 10 seconds to restore to factory defaults |  |
| `Q040` | fault | Something is wrong, a restart may help | restart | Malfunction. Please try to restart |  |
| `Q041` | fault | Broken down, needs a rest | switch off, wait a while | Something went wrong, please turn off and wait a while |  |
| `Q056` | fault | Broken down, the app knows more | follow the app |  | *not in the German package* |
| `Q084` | fault | Something went wrong. Chinese is a joke: "my brain is fried" |  | Something went wrong | *not in the German package* |
| `Q099` | fault | The program crashed |  |  | *not in the German package* |
| `Q082` | fault | Too hot, switches itself off to cool down |  |  | *not in the German package* |
| `Q370` | fault | Battery abnormal | take it off the dock, hold the power button to switch off, contact service | Battery abnormal. Move the robot away from the dock, hold the power button to turn it off, and contact after-sales service |  |
| `Q371` | fault | Main unit abnormal, like `Q370`; Chinese names a service number | take it off the dock, hold the power button to switch off, contact service |  | *not in the German package* |

## Cleaning

| File | Kind | Used for | Must say | English package | Baozi says |
| --- | --- | --- | --- | --- | --- |
| `Q009` | status | Starting a spot: "I'll clean here" |  | Okay, I'm going to clean here | Okay, ich putze hier. |
| `Q044` | status | Starting an area: "I'll clean this area" |  | Okay, I'm going to clean this area | Okay, ich putze diesen Bereich. |
| `Q046` | status | Starting somewhere else: "I'll clean there" |  | Okay, I'm going to clean there | Okay, ich putze dort. |
| `Q008` | status | Chatter while cleaning |  | Cleaning makes me happy | Putzen macht mich glücklich! |
| `Q007` | status | Paused, "take a break" |  | Take a break | Katzenpause! |
| `Q083` | status | The same as `Q007` |  |  | *not in the German package* |
| `Q010` | status | Cleaning done, going back to the dock |  | Cleaning task completed, going to charge | Alle Staubmäuse gefangen! Ich geh in mein Körbchen. |
| `Q063` | status | Cleaning done |  |  | *not in the German package* |
| `Q093` | status | Cleaning in a chosen mode |  | customized cleaning | Ich putze heute nach deinen Wünschen. |
| `Q076` | status | The cleaning mode was changed |  |  | *not in the German package* |
| `Q055` | status | Skips this place for now and comes back later |  | I'll come back later | Ich komme später wieder. |
| `Q058` | status | A door seems to be closed |  | This door seems to be closed | Die Tür ist zu. Unerhört! Mach sofort auf! |
| `Q059` | hint | Too many obstacles around it | clear the surroundings | Please remove the surrounding obstacles | Hier liegt zu viel herum. Räum bitte auf! |
| `Q126` | hint | Cannot reach the chosen area |  | Sorry, I cannot go to the area you specified | Da komme ich leider nicht hin. |
| `Q127` | hint | Started inside a no-go zone | start it outside the zone | Please restart away from the off-limit area | Hier darf ich nicht hin. Bitte starte mich woanders. |
| `Q077` | status | A joke: "Your home is too big, buy another one to keep me company" |  |  | *not in the German package* |
| `Q060` | status | Chatter: "Master, I'm a good boy" |  |  | *not in the German package* |
| `Q098` | status | Chatter, perhaps when it is teased: "Stop it, I'm so tired" |  |  | *not in the German package* |
| `Q205` | hint | A room has no name yet | name the room in the app first |  | *not in the German package* |

## Schedules, quiet hours, alarm

| File | Kind | Used for | Must say | English package | Baozi says |
| --- | --- | --- | --- | --- | --- |
| `Q047` | status | The time of a scheduled cleaning has come, it starts |  | Scheduled cleaning time has arrived. Starting | Zeit für meinen Rundgang durchs Revier. |
| `Q092` | status | The same as `Q047`, in other words |  | Scheduled cleaning started | Zeit zum Putzen! Die Jagd beginnt. |
| `Q095` | status | A schedule was saved |  |  | *not in the German package* |
| `Q096` | status | Quiet hours were saved |  |  | *not in the German package* |
| `Q106` | status | A timer has run out |  |  | *not in the German package* |
| `Q143` | status | Alarm clock: time to get up |  | It's time to get up | Aufstehen! Ich habe Hunger! |

## Battery and dock

| File | Kind | Used for | Must say | English package | Baozi says |
| --- | --- | --- | --- | --- | --- |
| `Q011` | status | Battery low, going to charge |  | Low battery going to charge | Mein Akku ist müde. Ich gehe jetzt in mein Körbchen. |
| `Q097` | status | Going back to recharge |  |  | *not in the German package* |
| `Q012` | status | Arrived at the dock, charging starts |  | Beginning to charge | Oh, das tut gut! Ich schnurre gleich. |
| `Q014` | status | Charging; Chinese hums a tune first |  | charging | Ich lade auf. Bitte nicht stören. |
| `Q013` | status | The way back to the dock was paused. English and German wrongly say that charging is paused |  | Charging is paused | Moment, ich gehe noch nicht in mein Körbchen. |
| `Q085` | status | Goes on with charging |  |  | *not in the German package* |
| `Q015` | status | Fully charged |  |  | *not in the German package* |
| `Q016` | status | Charged, goes on with the cleaning |  | Fully charged, resuming cleaning | Ich bin wieder satt! Weiter geht die Jagd. |
| `Q121` | status | Enough charge, goes on with the cleaning |  | Charged, ready to resume cleaning | Ich bin wieder satt. Weiter geht es! |
| `Q017` | hint | Battery too low for this | try again later | Battery low, please try again | Mein Akku ist leer. Versuch es später noch einmal. |
| `Q042` | hint | Battery low | charge it | Battery low, please recharge | Ich brauche Strom! Mein Akku ist leer. |
| `Q061` | status | Back at the dock: "Master, I'm back" |  |  | *not in the German package* |
| `Q088` | status | Looking for the dock | wait |  | *not in the German package* |
| `Q102` | status | Doesn't know where it is, so it looks for the dock |  |  | *not in the German package* |
| `Q183` | status | Lost; looks around to find the way back to the dock |  | I'm lost, I will explore the current environment before docking | Ich habe mich verlaufen. Ich sehe mich erst einmal um. |
| `Q064` | hint | The dock was not found |  |  | *not in the German package* |
| `Q039` | hint | Could not get back to the dock | put it back on the dock | Charging failed because the charging dock cannot be located | Wer hat mein Körbchen versteckt? |
| `Q065` | hint | The same as `Q039`, only the request | put it back on the dock |  | *not in the German package* |
| `Q118` | hint | Something is in the way around the dock | clear the area around the dock | Please remove obstacles around the charging dock | Bitte mach den Platz vor meinem Körbchen frei. |
| `Q119` | hint | The sensor that finds the dock is dirty | wipe the front sensor | Please wipe the front sensor so I can locate the charging dock |  |
| `Q054` | hint | The front infrared sensor is dirty | wipe the front infrared sensor |  | *not in the German package* |
| `Q128` | fault | Battery damaged or missing |  | The battery is damaged or not installed |  |
| `Q159` | fault | Charging does not work | contact service | The charging function is faulty, please contact customer service |  |
| `Q168` | hint | Charging, so it cannot start here | put it where it should clean, then start | The device is charging. Please place it in the specified area and then start cleaning |  |
| `Q171` | hint | The charging plug is still in the robot | pull out the plug | Please remove the charging plug from the main unit before operating |  |

## Map and position

| File | Kind | Used for | Must say | English package | Baozi says |
| --- | --- | --- | --- | --- | --- |
| `Q048` | status | Finds out where it is | wait |  | *not in the German package* |
| `Q049` | status | Finds out again where it is | wait |  | *not in the German package* |
| `Q144` | status | Is finding out where it is |  | Location setting |  |
| `Q145` | status | Knows where it is |  | Location setting successful |  |
| `Q051` | status | The same as `Q145` |  |  | *not in the German package* |
| `Q050` | status | Doesn't know where it is, makes a new map |  |  | *not in the German package* |
| `Q052` | status | Doesn't know where it is, goes back to charge |  |  | *not in the German package* |
| `Q023` | status | Finds out again where it is and plans its way anew |  | Map data invalid, planning route again |  |
| `Q072` | fault | Doesn't know where it is, cannot clean |  | Location settings failed, unable to clean | Ich weiß nicht, wo ich bin. So kann ich nicht putzen. |
| `Q073` | fault | Doesn't know where it is, cannot find the dock |  | Location settings failed, unable to find charging dock | Ich habe mich verlaufen und finde mein Körbchen nicht. |
| `Q104` | fault | Doesn't know where it is, the cleaning is paused |  | Location settings failed, cleaning tasks suspended | Ich weiß nicht, wo ich bin. So kann ich nicht putzen. |
| `Q195` | status | Starting a map |  |  | *not in the German package* |
| `Q181` | status | New surroundings, starting a map |  | New environment found. Start to create the map | Ich erkunde mein Revier. |
| `Q179` | status | Exploring the rooms |  | Exploring the room environment | Ich erkunde mein Revier. |
| `Q182` | status | Exploring the rooms | wait | Exploring the room environment, please wait | Ich erkunde mein Revier. Bitte warte kurz. |
| `Q086` | status | Scanning the map | wait |  | *not in the German package* |
| `Q087` | status | Planning its way | wait |  | *not in the German package* |
| `Q180` | hint | Changed to the current map | choose the cleaning area again | Switched to the current map, reset the cleaning area |  |

## Stuck or standing badly

| File | Kind | Used for | Must say | English package | Baozi says |
| --- | --- | --- | --- | --- | --- |
| `Q034` | hint | Trapped | free it (English: start it somewhere else) | I'm stuck. Restart me somewhere else | Ich stecke fest! Kannst du mir helfen? |
| `Q031` | hint | Chinese: the front bumper is stuck. English and German: "I'm stuck" | free the bumper, start it somewhere else | I'm stuck. Restart me somewhere else | Ich stecke fest! Dosenöffner, hilf mir! |
| `Q089` | status | Trapped, tries to free itself |  | The robot is stuck and is trying to get away | Ich stecke fest. Ich versuche, hier raus zu kommen. |
| `Q090` | status | The way is blocked, tries another one |  | Path is blocked, trying other paths | Hier komme ich nicht durch. Ich suche einen anderen Weg. |
| `Q053` | status | The wheels seem to be slipping |  |  | *not in the German package* |
| `Q026` | hint | Cannot start here | put it somewhere else | Please restart me somewhere else | Bitte setz mich woanders hin und starte mich neu. |
| `Q081` | hint | The same as `Q026` | put it somewhere else, restart | Please restart me in a new place | Bitte setz mich woanders hin und starte mich neu. |
| `Q035` | hint | Standing at an angle | put it on level floor | Floor uneven. Please restart me on an even surface |  |
| `Q125` | hint | Lifted off the floor | put it back on the floor, then start | Please put me back on the floor, then restart | Bitte stell mich auf den Boden und starte mich neu. |

## Dust box

| File | Kind | Used for | Must say | English package | Baozi says |
| --- | --- | --- | --- | --- | --- |
| `Q020` | status | Dust box taken out |  | Dust bin removed | Wo ist mein Staubbehälter hin? |
| `Q021` | status | Dust box put back |  | Dust bin returned | Mein Staubbehälter ist wieder da. Vielen Dank! |
| `Q024` | hint | Dust box missing | put it in | Dust bin missing | Wo ist denn mein Staubbehälter? |
| `Q032` | hint | Dust box full | empty the dust box, clean the filter | The dust bin is full. Please clear the dust bin and filter | Ich bin pappsatt! Bitte leere meinen Staubbehälter. |
| `Q033` | hint | Dust box and filter are dirty | clean the dust box and the filter | Please clean the dust bin and the filter surface | Bitte reinige meinen Staubbehälter und den Filter. |
| `Q116` | hint | Dust box not emptied for a long time | empty the dust box | Please clean the dust bin | Bitte leere meinen Staubbehälter. |
| `Q057` | hint | Dust box filter clogged or not seated properly | check the filter |  | *not in the German package* |

## Brushes, wheels, fan

| File | Kind | Used for | Must say | English package | Baozi says |
| --- | --- | --- | --- | --- | --- |
| `Q036` | hint | Driving wheel stuck | help, free the wheel | Driving wheel seems to be stuck. Please help me | Mein Rad klemmt. Bitte hilf mir! |
| `Q037` | hint | Main brush stuck | help, free the main brush | Main brush seems to be stuck. Please help me | Ich hab ein Haarknäuel! Schau mal nach meiner Hauptbürste. |
| `Q038` | hint | Side brush stuck | help, free the side brush | Side brush seems to be stuck. Please help me | Meine Seitenbürste klemmt. Bitte hilf mir! |
| `Q066` | fault | Fan doesn't work properly |  | Fan isn't working properly |  |
| `Q153` | fault | Motor of the left wheel | contact service | The motor on the left wheel is faulty, please contact customer service |  |
| `Q154` | fault | Motor of the right wheel | contact service | The motor on the right wheel is faulty. Please contact customer service |  |
| `Q155` | fault | Motor of the side brush | contact service | The motor on the side brush is faulty, please contact customer service |  |
| `Q156` | fault | Motor of the main brush | contact service | The motor on the middle brush is faulty. Please contact customer service |  |
| `Q157` | fault | Motor of the fan | contact service | The motor on the fan is faulty, please contact customer service |  |
| `Q130` | hint | The protective strip is still on | take off the protective strip at the bumper | Please take off the anti-collision bar |  |
| `Q160` | hint | The switch at the bottom is off | switch it on | Please turn on the switch on the bottom and then proceed with your operations | *not in the German package* |
| `Q169` | hint | The switch at the side is off | switch it on | Please turn on the switch on the side and then continue with the operation |  |

## Sensors and radar

| File | Kind | Used for | Must say | English package | Baozi says |
| --- | --- | --- | --- | --- | --- |
| `Q025` | hint | Top radar seems covered |  | The top radar seems to be blocked |  |
| `Q120` | hint | Top radar may be pressed down | make sure that nothing presses on the top radar | Please make sure the top radar is not blocked |  |
| `Q133` | hint | Top radar may be covered | check whether the top radar is covered | Please check if the top radar is blocked |  |
| `Q131` | hint | Top radar may not turn | check whether the top radar turns, remove what blocks it | Please check if the top radar is rotating. If it is stuck, please clean any foreign substances |  |
| `Q030` | hint | Cover of the top radar is dirty | wipe the cover of the top radar | Please wipe the top radar cover and restart me somewhere else |  |
| `Q135` | hint | Cover of the top radar is stuck | help, free the cover | Radar cover is stuck. Please help |  |
| `Q132` | fault | Radar sends no data | contact service | Radar has no data. Please contact after-sales service |  |
| `Q134` | fault | Radar abnormal | contact service | Radar abnormal. Please contact after-sales service |  |
| `Q027` | hint | Drop sensors at the bottom are dirty | wipe the drop sensors | Please wipe the bottom anti-drop sensor and restart me somewhere else |  |
| `Q117` | hint | Drop sensors are dirty or it stands at an edge | wipe the drop sensors, start it in a safe place | Please wipe the bottom anti-drop sensor and restart me in a safe place |  |
| `Q028` | hint | Bumper sensor at the front is dirty | wipe the front bumper sensor | Please wipe the front anti-collision sensor and restart me somewhere else |  |
| `Q029` | hint | Wall sensor at the right is dirty | wipe the right wall sensor | Please wipe the right side, wall sensor, and restart me somewhere else |  |
| `Q176` | hint | Side radar may be covered; Chinese says the left one | check the side radar | The side obstacle avoidance radar is abnormal. Check whether it is blocked |  |
| `Q177` | hint | Front radar may be covered | check the front radar | The front obstacle avoidance radar is abnormal. Check whether it is blocked |  |
| `Q178` | hint | Carpet sensor at the bottom may be covered | check the carpet sensor | The carpet detection sensor is abnormal. Check whether it is blocked |  |

## Mopping

| File | Kind | Used for | Must say | English package | Baozi says |
| --- | --- | --- | --- | --- | --- |
| `Q074` | status | Water tank taken out |  | Water tank has been removed | Wo ist mein Wassertank hin? |
| `Q075` | status | Water tank put back |  | Water tank has been put back | Mein Wassertank ist wieder da. Vielen Dank! |
| `Q110` | status | Changes to mopping |  | Entering mopping mode | Jetzt kommt das Wasser. Ich mag kein Wasser! |
| `Q148` | status | Starts mopping |  | Start mopping | Jetzt wird der Boden nass! Ich mag kein Wasser. |
| `Q149` | status | Goes on mopping |  | Continue mopping | Weiter geht es mit dem Wasser. |
| `Q150` | status | Mopping done, going back to the dock |  | Mopping completed, going to charge | Fertig gewischt! Ich gehe jetzt in mein Körbchen. |
| `Q184` | status | Starts mopping and leaves out carpets |  | Start mopping. I will not clean the carpet area | Jetzt wird der Boden nass. Aber nicht der Teppich! |
| `Q111` | status | Mop holder or water tank taken out, stops mopping |  | Water tank has been removed. Exiting mopping mode | Mein Wassertank ist weg. Dann putze ich ohne Wasser. |
| `Q151` | hint | The suction power cannot be changed while mopping |  | Mopping mode, suction power cannot be adjusted |  |
| `Q112` | hint | Water tank missing | put the water tank back, then start | Please put the water tank back and restart | Bitte setz meinen Wassertank ein und starte mich neu. |
| `Q113` | hint | Not enough water | fill the water tank | Water insufficient. Please fill the water tank | Ich habe Durst! Bitte fülle meinen Wassertank auf. |
| `Q185` | hint | Carpet found | take off the mop holder before it cleans the carpet | Carpets detected. Remove a mopping pad bracket and clean | Hier liegt ein Teppich. Bitte nimm die Wischplatte ab. |
| `Q202` | hint | Mop holder missing | put on the mop holder before mopping |  | *not in the German package* |
| `Q204` | hint | Mop holder still on | take off the mop holder before vacuuming |  | *not in the German package* |
| `Q129` | fault | Water pump blocked, cannot mop | contact service | The water pump is stuck, unable to continue mopping. Please contact after-sales service |  |
| `Q158` | fault | Motor of the water pump | contact service | The motor on the water pump is faulty. Please contact customer service |  |
| `Q152` | fault | Vibration motor of the water tank |  | The vibration motor on the water tank is faulty | *not in the German package* |

## Suction and water levels

| File | Kind | Used for | Must say | English package | Baozi says |
| --- | --- | --- | --- | --- | --- |
| `Q161` | status | Suction: quiet |  | Quiet level | Ich schleiche ganz leise. |
| `Q162` | status | Suction: standard |  | Standard level | Ganz normale Kraft. |
| `Q163` | status | Suction: strong |  | Power level | Jetzt mit mehr Kraft! |
| `Q164` | status | Suction: maximum |  | Max Level | Jetzt mit voller Kraft! |
| `Q189` | status | Suction mode: quiet |  | Quiet mode | Ich schleiche ganz leise. |
| `Q190` | status | Suction mode: standard |  | Standard mode | Ganz normale Kraft. |
| `Q191` | status | Suction mode: strong |  | Powerful mode | Jetzt mit mehr Kraft! |
| `Q192` | status | Suction mode: maximum |  | Max mode | Jetzt mit voller Kraft! |
| `Q165` | status | Water: little |  | Low water level | Nur ein bisschen Wasser. |
| `Q166` | status | Water: medium |  | Medium water level | Nicht zu viel Wasser. |
| `Q167` | status | Water: much |  | High water level | Ganz viel Wasser! |
| `Q186` | status | Water spray: little |  | Low water spray | Nur ein bisschen Wasser. |
| `Q187` | status | Water spray: medium |  | Medium water spray | Nicht zu viel Wasser. |
| `Q188` | status | Water spray: much |  | High Water Spray | Ganz viel Wasser! |

## Page, app and remote control

| File | Kind | Used for | Must say | English package | Baozi says |
| --- | --- | --- | --- | --- | --- |
| `Q045` | status | Answer to "find robot" |  | I'm here | Hier bin ich, mein Süßer! |
| `Q114` | status | Steering by hand starts |  | The remote control is on | Du steuerst mich jetzt. Sei lieb zu mir! |
| `Q115` | status | Steering by hand ends |  | The remote control is off | Ich laufe wieder alleine. |
| `Q141` | status | A physical remote control was paired |  | Remote control matched | Ich höre jetzt auf deine Fernbedienung. |
| `Q142` | status | A physical remote control was unpaired |  | Remote control unbound | Ich höre nicht mehr auf deine Fernbedienung. |
| `Q107` | status | The volume was set |  | Volume set | Ist das laut genug? |
| `Q146` | status | Sound on |  | Sound on | Ich darf wieder reden! |
| `Q147` | status | Sound off |  | Sound off | Na gut, ich bin still. |
| `Q062` | status | A setting was saved |  |  | *not in the German package* |
| `Q094` | status | An area was set |  | Regional settings set |  |
| `Q080` | hint | That didn't work | try again |  | *not in the German package* |
| `Q194` | status | Collecting logs |  | Obtaining logs |  |
| `Q068` | status | A self-test passed |  |  | *not in the German package* |
| `Q069` | fault | A self-test failed |  |  | *not in the German package* |

## Wi-Fi and account

| File | Kind | Used for | Must say | English package | Baozi says |
| --- | --- | --- | --- | --- | --- |
| `Q193` | status | Switched on, waits for its Wi-Fi setup |  | Device started and entered network configuration mode |  |
| `Q005` | hint | Wi-Fi was reset | connect it again as the app says | Wi-Fi reset. Follow the instructions in the app to connect the robot to your phone |  |
| `Q201` | hint | The phone is connected to the robot's own Wi-Fi | go back to the app |  | *not in the German package* |
| `Q079` | status | Connecting to the account starts |  | Starting to connect | Ich verbinde mich. Einen Moment! |
| `Q004` | status | Connected; Chinese adds "What can I do for you, master?" |  | Connected | Verbunden! Ich kann dich hören. |
| `Q140` | status | Nothing happened for a long time, leaves the Wi-Fi setup |  | Not operated for a long time. Exiting network setup mode |  |
| `Q103` | fault | Wrong Wi-Fi password | reset the Wi-Fi, enter the right password | The password is incorrect. Please reset Wi-Fi and enter the correct password |  |
| `Q139` | fault | Received no Wi-Fi name and password | try again | Account and password information not received. Please try again |  |
| `Q078` | fault | Connecting to the account failed | try again | Linking failed. Please try again | *not in the German package* |
| `Q136` | fault | No connection to the router (error 1001) |  | Failed to connect to router |  |
| `Q137` | fault | No connection to the vendor's cloud (error 1002) |  | Failed to connect to cloud server |  |
| `Q138` | fault | No connection to the internet provider (error 1003) |  | Failed to connect to the local network |  |
| `Q172` | fault | No internet, name lookup failed (error E005) |  | Failed to access the internet, DNS resolution failed. E005 |  |
| `Q173` | fault | No internet, certificate check failed (error E006) |  | Failed to access the internet, certificate verification failed. E006 |  |

## Firmware

| File | Kind | Used for | Must say | English package | Baozi says |
| --- | --- | --- | --- | --- | --- |
| `Q018` | status | Update starts |  | Starting firmware upgrade |  |
| `Q067` | status | Update is running | do not use it |  | *not in the German package* |
| `Q123` | status | The same as `Q067` | do not use it | Please do not use while upgrading |  |
| `Q019` | status | Update done |  | Firmware upgraded |  |
| `Q070` | fault | Update failed |  | The firmware upgrade failed |  |
| `Q124` | hint | Update has to be repeated | start the update again | Please upgrade the firmware again |  |
| `Q071` | hint | Update only on the dock | put it on the dock |  | *not in the German package* |
| `Q122` | hint | Update only on the dock and with enough charge | put it on the dock, charge to more than 20 % | Please put me back in the charging dock and check that the battery level is above 20% before upgrading |  |
