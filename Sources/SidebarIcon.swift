import AppKit

let arguments = CommandLine.arguments
guard arguments.count == 3, let image = NSImage(contentsOfFile: arguments[1]) else {
    throw CocoaError(.fileReadCorruptFile)
}
let destination = URL(fileURLWithPath: arguments[2], isDirectory: true)

for size in [16, 18, 32] {
    for scale in [1, 2] {
        let pixels = size * scale
        let bounds = NSRect(x: 0, y: 0, width: pixels, height: pixels)
        guard let bitmap = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: pixels,
                pixelsHigh: pixels, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true,
                isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0),
              let context = NSGraphicsContext(bitmapImageRep: bitmap) else {
            throw CocoaError(.fileWriteUnknown)
        }
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current = context
        context.imageInterpolation = .high
        image.draw(in: bounds, from: .zero, operation: .copy, fraction: 1)
        NSColor.black.setFill()
        bounds.fill(using: .sourceIn)
        NSGraphicsContext.restoreGraphicsState()
        guard let png = bitmap.representation(using: .png, properties: [:]) else {
            throw CocoaError(.fileWriteUnknown)
        }
        let suffix = scale == 2 ? "@2x" : ""
        try png.write(to: destination.appendingPathComponent("sidebar_\(size)x\(size)\(suffix).png"))
    }
}
