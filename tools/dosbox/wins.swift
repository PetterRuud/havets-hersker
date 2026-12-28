import CoreGraphics
let l = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as! [[String:Any]]
for w in l { let o = w["kCGWindowOwnerName"] as? String ?? ""
 if o.lowercased().contains("dosbox") { print(w["kCGWindowNumber"]!, o, w["kCGWindowName"] ?? "", w["kCGWindowBounds"]!) } }
