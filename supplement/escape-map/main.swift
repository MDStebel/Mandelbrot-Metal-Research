// Read untouched source and preview mandelbrotKernel, classifying by rendered BGRA.
// Invoke from the app checkout with one output-directory path, see README.md.
import Foundation
import Metal
enum FractalMode: Int {
    case mandelbrot = 0, julia = 1
    static let defaultJuliaC = SIMD2<Double>(-0.8, 0.156)
}
struct OrbitPoint {
    let x: SIMD4<Float>
    let y: SIMD4<Float>
}
guard CommandLine.arguments.count == 2 else { fatalError("Specify one output directory.") }
let destination = URL(fileURLWithPath: CommandLine.arguments[1],isDirectory:true)
guard let device = MTLCreateSystemDefaultDevice(),
      let queue = device.makeCommandQueue() else { fatalError("No Metal device.") }
let shader = try String(contentsOfFile: "MandelbrotMetal/Mandelbrot.metal",encoding:.utf8)
let preview = URL(fileURLWithPath:"MacRenderer/Mandelbrot-Metal-Mac-Renderer-1.0.0-preview/MandelbrotMetalRenderer_FractalRenderCore.bundle/Contents/Resources/Resources/Mandelbrot.metallib")
func split(_ value: SIMD2<Double>) -> (SIMD2<Float>, SIMD2<Float>) {
    let high = SIMD2<Float>(value)
    return (high,SIMD2<Float>(value-SIMD2<Double>(high)))
}
func texture(_ w:Int, _ h:Int, _ format:MTLPixelFormat, _ usage:MTLTextureUsage) -> MTLTexture {
    let desc = MTLTextureDescriptor.texture2DDescriptor(pixelFormat:format,width:w,height:h,mipmapped:false)
    desc.storageMode = .shared
    desc.usage = usage
    return device.makeTexture(descriptor:desc)!
}
let w=513,h=257,step=1e-20,anchor = -2.0
let limit=48,n=w*h
let off = SIMD2<Double>(-Double(w/2)*step,-Double(h/2)*step)
let origin = split(SIMD2<Double>(anchor,0)+off)
let stepParts = split(SIMD2<Double>(repeating:step))
let relative = split(off)
let output = texture(w,h,.bgra8Unorm,.shaderWrite)
let height = texture(1,1,.r32Float,.shaderWrite)
let lut = texture(1,1,.bgra8Unorm,.shaderRead)
var white = UInt32.max
lut.replace(region:MTLRegionMake2D(0,0,1,1),mipmapLevel:0,withBytes:&white,bytesPerRow:4)
var z=DD(0.0), orbit=[OrbitPoint]()
for k in 1...limit {
    z=ddAdd(ddMul(z,z),DD(anchor))
    precondition(z.hi == (k==1 ? -2 : 2) && z.lo == 0)
    orbit.append(OrbitPoint(x:ddFloatExpansion(z),y:.zero))
}
let refs=orbit.withUnsafeBytes {device.makeBuffer(bytes:$0.baseAddress!,length:$0.count,options:.storageModeShared)!}
let dummy=device.makeBuffer(length:256,options:.storageModeShared)!
let diag=device.makeBuffer(length:64,options:.storageModeShared)!
print(device.name, ProcessInfo.processInfo.operatingSystemVersionString)
print("W",w,"H",h,"h",step,"c0",anchor,"N",1,"through",limit)
print("relative origin",relative,"step",stepParts)
for name in ["fast","safe","preview"] {
    let library: MTLLibrary
    if name=="preview" {
        library=try device.makeLibrary(URL:preview)
    } else {
        let opts=MTLCompileOptions()
        opts.mathMode = name=="fast" ? .fast : .safe
        opts.mathFloatingPointFunctions = name=="fast" ? .fast : .precise
        opts.languageVersion = .version3_0
        library=try device.makeLibrary(source:shader,options:opts)
    }
    let function = library.makeFunction(name:"mandelbrotKernel")!
    let pipeline = try device.makeComputePipelineState(function:function)
    var first=[UInt8](repeating:0,count:n), mask=Data()
    let empty=[UInt32](repeating:0xdeadbeef,count:n)
    var pixels=[UInt32](repeating:0,count:n)
    for k in 1...limit {
        empty.withUnsafeBytes { output.replace(region:MTLRegionMake2D(0,0,w,h),mipmapLevel:0,withBytes:$0.baseAddress!,bytesPerRow:w*4) }
        var u=MandelbrotUniforms(origin:origin.0,step:stepParts.0,maxIt:Int32(k),size:.init(UInt32(w),UInt32(h)),pixelStep:0,subpixelSamples:1,palette:3,deepMode:2,contrast:1,originHi:origin.0,originLo:origin.1,stepHi:stepParts.0,stepLo:stepParts.1,perturbation:1,refCount:Int32(k),c0:.init(Float(anchor),0))
        u.infinityMode=1
        u.referenceOriginHi=relative.0
        u.referenceOriginLo=relative.1
        memset(diag.contents(),0,64)
        let command=queue.makeCommandBuffer()!
        let encoder=command.makeComputeCommandEncoder()!
        encoder.setComputePipelineState(pipeline)
        encoder.setBytes(&u,length:MemoryLayout<MandelbrotUniforms>.stride,index:0)
        encoder.setBuffer(refs,offset:0,index:1)
        encoder.setBuffer(dummy,offset:0,index:2)
        encoder.setBuffer(diag,offset:0,index:3)
        encoder.setTexture(output,index:0)
        encoder.setTexture(lut,index:1)
        encoder.setTexture(height,index:2)
        encoder.dispatchThreads(.init(width:w,height:h,depth:1),threadsPerThreadgroup:.init(width:16,height:8,depth:1))
        encoder.endEncoding()
        command.commit()
        command.waitUntilCompleted()
        guard command.status == .completed else { fatalError(String(describing: command.error)) }
        precondition(diag.contents().assumingMemoryBound(to:UInt32.self).pointee==0)
        pixels.withUnsafeMutableBytes { output.getBytes($0.baseAddress!,bytesPerRow:w*4,from:MTLRegionMake2D(0,0,w,h),mipmapLevel:0) }
        var packed=[UInt8](repeating:0,count:(n+7)/8)
        var escaped=0,nonmonotone=0
        for i in 0..<n {
            if pixels[i]==0xffffffff {
                if first[i]==0 { first[i]=UInt8(k) }
                packed[i/8] |= 1 << (i%8)
                escaped+=1
            } else {
                precondition(pixels[i]==0xff000000)
                if first[i]>0 { nonmonotone+=1 }
            }
        }
        print(name,"N",k,"white",escaped,"previously white now black",nonmonotone)
        mask.append(contentsOf:packed)
    }
    try Data(first).write(to:destination.appendingPathComponent(name+".bin"),options:.atomic)
    try mask.write(to:destination.appendingPathComponent(name+".bits"),options:.atomic)
}
