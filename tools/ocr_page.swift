import Foundation
import ImageIO
import Vision

if CommandLine.arguments.count < 2 {
    FileHandle.standardError.write(Data("usage: swift tools/ocr_page.swift image.png\n".utf8))
    exit(2)
}

let path = CommandLine.arguments[1]
let url = URL(fileURLWithPath: path)

guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
      let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
    FileHandle.standardError.write(Data("cannot read image: \(path)\n".utf8))
    exit(1)
}

let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.usesLanguageCorrection = true

let preferredLanguages = ["pl-PL", "en-US"]
let supported = (try? request.supportedRecognitionLanguages()) ?? []
let usable = preferredLanguages.filter { supported.contains($0) }
if !usable.isEmpty {
    request.recognitionLanguages = usable
}

let handler = VNImageRequestHandler(cgImage: image, options: [:])
try handler.perform([request])

let observations = (request.results ?? []).compactMap { observation -> (CGFloat, CGFloat, String)? in
    guard let candidate = observation.topCandidates(1).first else { return nil }
    let box = observation.boundingBox
    return (1 - box.maxY, box.minX, candidate.string)
}

for item in observations.sorted(by: { ($0.0, $0.1) < ($1.0, $1.1) }) {
    print(item.2)
}
