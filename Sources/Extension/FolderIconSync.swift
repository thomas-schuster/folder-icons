import Cocoa
import FinderSync

/// Finder Sync extension whose only job is to "watch" the configured folders.
/// Finder shows the extension's icon for watched folders in the sidebar.
/// The folder list is baked into the extension's Info.plist (key `FIFolders`) at build time.
@objc(FolderIconSync)
final class FolderIconSync: FIFinderSync {
    override init() {
        super.init()
        let paths = Bundle.main.object(forInfoDictionaryKey: "FIFolders") as? [String] ?? []
        FIFinderSyncController.default().directoryURLs = Set(paths.map { URL(fileURLWithPath: $0, isDirectory: true) })
        NSLog("FolderIconSync: watching %@", paths)
    }
}
