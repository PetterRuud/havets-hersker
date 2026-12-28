import CoreGraphics
import AppKit
import Foundation
// ev pid ox oy scale  cmds: c x y | r x y | m x y | d x y | u x y | k code | s secs
let a = CommandLine.arguments
let pid = pid_t(a[1])!
let ox = Double(a[2])!, oy = Double(a[3])!, sc = Double(a[4])!
NSRunningApplication(processIdentifier: pid)?.activate(options: [])
usleep(250000)
func P(_ x:String,_ y:String)->CGPoint { CGPoint(x: ox+Double(x)!*sc, y: oy+Double(y)!*sc) }
func home(){ post(.mouseMoved,CGPoint(x:ox+1140,y:oy+850)); usleep(70000); post(.mouseMoved,CGPoint(x:ox,y:oy)); usleep(70000) }
func post(_ t:CGEventType,_ p:CGPoint,_ b:CGMouseButton = .left){ CGEvent(mouseEventSource:nil,mouseType:t,mouseCursorPosition:p,mouseButton:b)?.post(tap:.cghidEventTap) }
var i=5
while i<a.count { let c=a[i]
 switch c {
 case "m": home(); post(.mouseMoved,P(a[i+1],a[i+2])); usleep(120000); i+=3
 case "c": let p=P(a[i+1],a[i+2]); home(); post(.mouseMoved,p); usleep(180000); post(.leftMouseDown,p); usleep(90000); post(.leftMouseUp,p); usleep(150000); i+=3
 case "r": let p=P(a[i+1],a[i+2]); home(); post(.mouseMoved,p); usleep(180000); post(.rightMouseDown,p,.right); usleep(90000); post(.rightMouseUp,p,.right); usleep(150000); i+=3
 case "d": let p=P(a[i+1],a[i+2]); home(); post(.mouseMoved,p); usleep(180000); post(.leftMouseDown,p); usleep(120000); i+=3
 case "R": let p=P(a[i+1],a[i+2]); home(); post(.mouseMoved,p); usleep(180000); post(.rightMouseDown,p,.right); usleep(120000); i+=3
 case "U": post(.rightMouseUp,P(a[i+1],a[i+2]),.right); usleep(150000); i+=3
 case "L": for _ in 0..<Int(a[i+1])! { let k=CGKeyCode(103); let d=CGEvent(keyboardEventSource:nil,virtualKey:k,keyDown:true); d?.flags = .maskControl; d?.post(tap:.cghidEventTap); usleep(60000); let u=CGEvent(keyboardEventSource:nil,virtualKey:k,keyDown:false); u?.flags = .maskControl; u?.post(tap:.cghidEventTap); usleep(60000) }; i+=2
 case "x": let k=CGKeyCode(a[i+1])!; let d=CGEvent(keyboardEventSource:nil,virtualKey:k,keyDown:true); d?.flags = .maskControl; d?.post(tap:.cghidEventTap); usleep(90000); let u=CGEvent(keyboardEventSource:nil,virtualKey:k,keyDown:false); u?.flags = .maskControl; u?.post(tap:.cghidEventTap); usleep(200000); i+=2
 case "v": let dx=Int(Double(a[i+1])!), dy=Int(Double(a[i+2])!); let n=max(1,max(abs(dx),abs(dy))/3); var sx=0, sy=0; for k in 1...n { let tx=dx*k/n, ty=dy*k/n; let e=CGEvent(mouseEventSource:nil,mouseType:.mouseMoved,mouseCursorPosition:CGPoint(x:ox+400,y:oy+300),mouseButton:.left); e?.setIntegerValueField(.mouseEventDeltaX,value:Int64(tx-sx)); e?.setIntegerValueField(.mouseEventDeltaY,value:Int64(ty-sy)); e?.post(tap:.cghidEventTap); sx=tx; sy=ty; usleep(2000) }; usleep(100000); i+=3
 case "h": let p=P(a[i+1],a[i+2]); post(.mouseMoved,CGPoint(x:p.x+1,y:p.y)); usleep(60000); post(.mouseMoved,p); usleep(120000); post(.leftMouseDown,p); usleep(120000); i+=3
 case "g": post(.leftMouseDragged,P(a[i+1],a[i+2])); usleep(120000); i+=3
 case "u": post(.leftMouseUp,P(a[i+1],a[i+2])); usleep(150000); i+=3
 case "k": let k=CGKeyCode(a[i+1])!; CGEvent(keyboardEventSource:nil,virtualKey:k,keyDown:true)?.post(tap:.cghidEventTap); usleep(80000); CGEvent(keyboardEventSource:nil,virtualKey:k,keyDown:false)?.post(tap:.cghidEventTap); usleep(120000); i+=2
 case "K": let k=CGKeyCode(a[i+1])!; let d=CGEvent(keyboardEventSource:nil,virtualKey:k,keyDown:true); d?.flags = .maskCommand; d?.post(tap:.cghidEventTap); usleep(90000); let u=CGEvent(keyboardEventSource:nil,virtualKey:k,keyDown:false); u?.flags = .maskCommand; u?.post(tap:.cghidEventTap); usleep(200000); i+=2
 case "C": let p=P(a[i+1],a[i+2]); post(.leftMouseDown,p); usleep(160000); post(.leftMouseUp,p); usleep(200000); i+=3
 case "w": let p=P(a[i+1],a[i+2]); post(.mouseMoved,CGPoint(x:p.x+1,y:p.y)); usleep(60000); post(.mouseMoved,p); usleep(60000); i+=3
 case "D": let p=P(a[i+1],a[i+2]); for n in 1...2 { let d=CGEvent(mouseEventSource:nil,mouseType:.leftMouseDown,mouseCursorPosition:p,mouseButton:.left); d?.setIntegerValueField(.mouseEventClickState,value:Int64(n)); d?.post(tap:.cghidEventTap); usleep(45000); let u=CGEvent(mouseEventSource:nil,mouseType:.leftMouseUp,mouseCursorPosition:p,mouseButton:.left); u?.setIntegerValueField(.mouseEventClickState,value:Int64(n)); u?.post(tap:.cghidEventTap); usleep(70000) }; i+=3
 case "B": post(.leftMouseDown,P(a[i+1],a[i+2])); usleep(160000); i+=3
 case "V": let dx=Int(Double(a[i+1])!), dy=Int(Double(a[i+2])!); let n=max(1,max(abs(dx),abs(dy))/3); var sx=0, sy=0; for k in 1...n { let tx=dx*k/n, ty=dy*k/n; let e=CGEvent(mouseEventSource:nil,mouseType:.leftMouseDragged,mouseCursorPosition:CGPoint(x:ox+400,y:oy+300),mouseButton:.left); e?.setIntegerValueField(.mouseEventDeltaX,value:Int64(tx-sx)); e?.setIntegerValueField(.mouseEventDeltaY,value:Int64(ty-sy)); e?.post(tap:.cghidEventTap); sx=tx; sy=ty; usleep(4000) }; usleep(100000); i+=3
 case "s": usleep(UInt32(Double(a[i+1])!*1000000)); i+=2
 default: i+=1 }
}
