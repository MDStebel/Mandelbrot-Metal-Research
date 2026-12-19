import Foundation
import Metal
enum FractalMode:Int {case mandelbrot = 0, julia = 1
    static let defaultJuliaC = SIMD2<Double>(-0.8,0.156)
}
struct OrbitPoint {
    let x:SIMD4<Float>
    let y:SIMD4<Float>
}
guard let device = MTLCreateSystemDefaultDevice(),let queue = device.makeCommandQueue() else { print("No Metal device"); exit(1) }
let shader = try String(contentsOfFile: "MandelbrotMetal/Mandelbrot.metal",encoding:.utf8)
let first = shader.range(of:"inline int iterateInfinityPerturbation(")!.lowerBound
let last = shader.range(of:"// Rare recovery path for an exhausted/invalid")!.lowerBound
let counter = String(shader[first..<last]).replacingOccurrences(of:"inline int iterateInfinityPerturbation(",with:"inline int countedQS(thread int &rebases, thread int &firstRebase, ").replacingOccurrences(of:"dzx = actualX;",with:"++rebases; if(rebases==1)firstRebase=completed; dzx = actualX;")
let probes = """
kernel void inspectOrbit(constant MandelbrotUniforms& u [[buffer(0)]],
  device const InfinityReferenceOrbitPoint *orbit [[buffer(1)]], device float *info [[buffer(2)]],
  uint g [[thread_position_in_grid]]) {
    float x=0,y=0;
    int a = iterateInfinityFastPerturbation(float(g),0.0f,u,orbit,u.maxIt,x,y);
    int id=10*g;
    info[id]=a; info[id+1]=x;
    int b = iterateInfinityPerturbation(float(g),0.0f,u,orbit,u.maxIt,x,y);
    info[id+2]=b; info[id+3]=x;
    int n=0,first=0;
    info[id+4]=countedQS(n,first,float(g),0.0f,u,orbit,u.maxIt,x,y);
    info[id+5]=n;info[id+6]=first;
    int c=iterateMandelQSFromReference(float(g),0.0f,u,orbit,u.maxIt,x,y);
    info[id+7]=c;
    ds2 rx,ry;dd2 xd,yd;
    mapComplexDSOffset(float(g),0.0f,u,rx,ry);
    info[id+8]=iterateMandelDD(rx,ry,u.maxIt,x,y,xd,yd);
    info[id+9]=x;
}
"""
print(device.name,ProcessInfo.processInfo.operatingSystemVersionString)
print("stride",MemoryLayout<MandelbrotUniforms>.stride,"orbit",MemoryLayout<OrbitPoint>.stride)
func split(_ x: Double) -> (SIMD2<Float>,SIMD2<Float>) {
    let h = Float(x)
    return (SIMD2(h,0),SIMD2(Float(x-Double(h)),0))
}
func tex(_ w:Int,_ fmt:MTLPixelFormat, _ usage:MTLTextureUsage) -> MTLTexture {
    let d=MTLTextureDescriptor.texture2DDescriptor(pixelFormat:fmt,width:w,height:1,mipmapped:false)
    d.storageMode = .shared; d.usage = usage
    return device.makeTexture(descriptor:d)!
}
for safe in [false,true] {
 let opt = MTLCompileOptions()
 opt.mathMode = safe ? .safe : .fast
 opt.mathFloatingPointFunctions = safe ? .precise : .fast
 opt.languageVersion = .version3_0
 let library=try device.makeLibrary(source:shader + "\n" + counter + "\n" + probes,options:opt)
 let computed=try device.makeComputePipelineState(function:library.makeFunction(name:"inspectOrbit")!)
 let clean=try device.makeLibrary(source:shader,options:opt)
 let normal=try device.makeComputePipelineState(function:clean.makeFunction(name:"mandelbrotKernel")!)
 let bundled=try device.makeLibrary(URL:URL(fileURLWithPath:"MacRenderer/Mandelbrot-Metal-Mac-Renderer-1.0.0-preview/MandelbrotMetalRenderer_FractalRenderCore.bundle/Contents/Resources/Resources/Mandelbrot.metallib"))
 let packaged=try device.makeComputePipelineState(function:bundled.makeFunction(name:"mandelbrotKernel")!)
 print("safe",safe)
 let cases:[(Double, Double,Int,Int,[Int])] = [
    (-1, pow(2.0,-27),257,8,[128,256]),
    (-2, 1.0e-20, 3, 23,[0,1,2]),
    (-2, 1.0e-20, 3, 24,[0,1,2]),
    (-2, 1.0e-20, 3, 128,[0,1,2]),
    (2+pow(2.0,-27),pow(2.0,-27), 32, 32,[14,16]),
    (0.25+1.0e-5,1.0e-8,257,1061,[0]),
    (0.25+1.0e-5,1.0e-8,257,1062,[0]),
    (0.25+1.0e-5,1.0e-8,257,2048,[0,128,256])
 ]
 for (anchor,h,w,limit,picks) in cases {
    var z=DD(0.0), orbit=[OrbitPoint]()
    for _ in 0..<limit {
        z=ddAdd(ddMul(z,z),DD(anchor))
        orbit.append(OrbitPoint(x:ddFloatExpansion(z),y:.zero))
        let m=ddMul(z,z)
        if m.hi>4 || (m.hi==4 && m.lo>0) {break}
    }
    let half=Double(w-1)*0.5, off = -half*h
    let orig=split(anchor+off), step=split(h), rel=split(off)
    var u=MandelbrotUniforms(origin:orig.0,step:.init(repeating:Float(h)),maxIt:Int32(limit),size:.init(UInt32(w),1),pixelStep:0,subpixelSamples:1,palette:3,deepMode:2,contrast:1,originHi:orig.0,originLo:orig.1,stepHi:.init(repeating:step.0.x),stepLo:.init(repeating:step.1.x),perturbation:1,refCount:Int32(orbit.count),c0:.init(Float(anchor),0))
    u.infinityMode=1; u.referenceOriginHi=rel.0; u.referenceOriginLo=rel.1
    let refs=orbit.withUnsafeBytes {device.makeBuffer(bytes:$0.baseAddress!,length:$0.count,options:.storageModeShared)!}
    let info=device.makeBuffer(length:40*w,options:.storageModeShared)!
    let dummy=device.makeBuffer(length:256,options:.storageModeShared)!
    let diag=device.makeBuffer(length:64,options:.storageModeShared)!
    let output=tex(w,.bgra8Unorm,.shaderWrite)
    let backup=tex(w,.bgra8Unorm,.shaderWrite)
    let heights=tex(1,.r32Float,.shaderWrite)
    let palette=tex(1,.bgra8Unorm,.shaderRead)
    var white=UInt32.max
    palette.replace(region:MTLRegionMake2D(0,0,1,1),mipmapLevel:0,withBytes:&white,bytesPerRow:4)
    let cmd=queue.makeCommandBuffer()!
    for pipeline in [computed,normal,packaged] {
        let encoder=cmd.makeComputeCommandEncoder()!
        encoder.setComputePipelineState(pipeline)
        encoder.setBytes(&u,length:MemoryLayout<MandelbrotUniforms>.stride,index:0)
        encoder.setBuffer(refs,offset:0,index:1)
        encoder.setBuffer(pipeline === computed ? info:dummy,offset:0,index:2)
        if pipeline !== computed {
            encoder.setBuffer(diag,offset:0,index:3)
            encoder.setTexture(pipeline === normal ? output:backup,index:0);encoder.setTexture(palette,index:1);encoder.setTexture(heights,index:2)
        }
        encoder.dispatchThreads(.init(width:w,height:1,depth:1),threadsPerThreadgroup:.init(width:8,height:1,depth:1))
        encoder.endEncoding()
    }
    cmd.commit();cmd.waitUntilCompleted()
    guard cmd.status == .completed else {print(cmd.error as Any);exit(1)}
    var p=[UInt32](repeating:0,count:w)
    p.withUnsafeMutableBytes { output.getBytes($0.baseAddress!,bytesPerRow:w*4,from:MTLRegionMake2D(0,0,w,1),mipmapLevel:0) }
    var bp=[UInt32](repeating:0,count:w)
    bp.withUnsafeMutableBytes { backup.getBytes($0.baseAddress!,bytesPerRow:w*4,from:MTLRegionMake2D(0,0,w,1),mipmapLevel:0) }
    let arr=info.contents().assumingMemoryBound(to:Float.self)
    print("c0",anchor,"step",h,"N",limit,"ref",orbit.count)
    for i in picks {
        let q=arr.advanced(by:10*i)
        print(i,"dC",(Double(i)-half)*h,"fast",q[0],q[1],"qs",q[2],q[3],"counted",q[4],"rebases",q[5],"first",q[6],"directQS",q[7],"dd2",q[8],q[9],"kernel",String(p[i],radix:16),"packaged",String(bp[i],radix:16))
    }
 }
}

