// Tells TypeScript that importing a model file with Vite's "?raw" suffix
// gives its text as a string (same idea as glsl-raw.d.ts).
declare module '*.obj?raw' {
    const content: string;
    export default content;
}

declare module '*.mtl?raw' {
    const content: string;
    export default content;
}
