/*
 * Class to read a model stored in Wavefront OBJ format, and its associated MTL file for materials.
 * For every model, there should be an instance of this class.
 *
 * Gilberto Echeverria
 * 2025-07-29
 */


'use strict';

// Description of the material properties that can be read from an MTL file
export interface Material {
    Ns?: number;  // Specular coefficient ("Shininess")
    Ka?: number[];  // The ambient a_color
    Ks?: number[];  // The specular a_color
    Kd?: number[];  // The diffuse color
    Ke?: number[];  // The emission color (lights that glow)
    mapKd?: string;
}

// Name of the material that is painted with the object's own color
// instead of the color in the MTL file (the car body).
const REPAINT_MATERIAL = 'body';

interface FaceRecord {
    v: string;  // Vertex index
    t?: string;  // Texture index (optional)
    n?: string;  // Normal index (optional)
}

// Temporary arrays to store the values in the OBJ file
interface ObjData {
    vertices: number[][];
    normals: number[][];
    textures: number[][];
    faces: FaceRecord[];
}

interface AtrributeArray {
    numComponents: number;
    data: number[];
}

// Final structure to be extported, in the format expected by WebGL
export interface ObjArrays {
    a_position: AtrributeArray;
    a_color: AtrributeArray;
    a_normal: AtrributeArray;
    a_texCoord: AtrributeArray;
}

export class ObjLoader {
    private materials: Record<string, Material> = {};
    private materialInUse: Material | undefined = undefined;
    private materialNameInUse: string = '';

    /*
     * Extract the elements in a face as encoded in an OBJ file.
     * As faces are read, pass the information into the array that will be used
     * to draw the object in WebGL.
     *
     * Receives:
     *  - parts: an array of strings found after the 'f' in the OBJ file.
     *  - objData: arrays with the values for vertex positions, vertex normals
     *       and texture coordinates. All previously read from the file.
     *  - arrays: structure that will be filled with the corresponding data
     *       in the order required.
     */
    parseFace(parts: string[], objData: ObjData, arrays: ObjArrays) {
        // A face in OBJ looks like:  f 2164/65/2164 2172/76/2172 1725/77/1725
        // This represents a triangle, delimited by vertices 2164, 2172 and 1725.
        // The texture coordinates are 65, 76 and 77.
        // The normals corresponding to the vertices are: 2164, 2172 and 1725.

        // If a face contains texutures or normals, split them into an array
        // The result of the following line should look like:
        // [['2164', '65, '2164'], ['2172', '76', '2172'], ['1725', '77', '1725']]
        let faceVerts: string[][] = parts.slice(1).map(face => face.split('/'));
        faceVerts.forEach(vert => {
            // OBJ indices start at 1; index 0 of each list is a dummy item
            const vertexIndex = parseInt(vert[0]);
            const textureIndex = vert[1] ? parseInt(vert[1]) : 0;
            const normalIndex = vert[2] ? parseInt(vert[2]) : 0;

            arrays.a_position.data.push(...objData.vertices[vertexIndex]);
            arrays.a_normal.data.push(...objData.normals[normalIndex]);
            arrays.a_texCoord.data.push(...objData.textures[textureIndex].slice(0, 2));

            // Color of the current material. The alpha value is used as a flag
            // for the shader: 0 = paint with the object's color, 2 = glows,
            // 1 = normal color with lighting.
            const material = this.materialInUse;
            const color = material?.Kd ?? [0.6, 0.6, 0.6];
            let flag = 1;
            if (this.materialNameInUse == REPAINT_MATERIAL) {
                flag = 0;
            } else if (material?.mapKd) {
                flag = 3;
            } else if (material?.Ke && material.Ke.some(value => value > 0)) {
                flag = 2;
            }
            arrays.a_color.data.push(color[0], color[1], color[2], flag);
        });
    }

    /*
     * Read the contents of an OBJ file received as a string.
     * Return an object called arrays, with the arrays necessary to build a
     * Vertex Array Object (VAO) for WebGL.
     */
    loadObj(objString: string): ObjArrays {
        return this.readObj(objString, 'none')[''];
    }

    loadObjGroups(objString: string): Record<string, ObjArrays> {
        return this.readObj(objString, 'object');
    }

    loadObjMaterials(objString: string): Record<string, ObjArrays> {
        return this.readObj(objString, 'material');
    }

    getMaterial(name: string): Material | undefined {
        return this.materials[name];
    }

    private readObj(objString: string, grouped: 'none' | 'object' | 'material'): Record<string, ObjArrays> {

        // Initialize a dummy item in the lists as index 0
        // This will make it easier to handle indices starting at 1 as used by OBJ
        const objData: ObjData = {
            vertices: [ [0, 0, 0] ],
            normals: [ [0, 0, 0] ],
            textures: [ [0, 0, 0] ],
            faces: [ ],
        };

        // The array with the attributes that will be passed to WebGL
        const groups: Record<string, ObjArrays> = {};
        let group = '';
        const getArrays = (): ObjArrays => {
            if (!groups[group]) {
                groups[group] = {
                    a_position: { numComponents: 3, data: [ ] },
                    a_color:    { numComponents: 4, data: [ ] },
                    a_normal:   { numComponents: 3, data: [ ] },
                    a_texCoord: { numComponents: 2, data: [ ] }
                };
            }
            return groups[group];
        };
        if (grouped == 'none') getArrays();

        let partInfo: number[];
        const lines = objString.split('\n');
        lines.forEach(line => {
            const parts = line.trim().split(/\s+/);
            const keyword = parts[0];

            if (keyword == 'v') {
                partInfo = parts.slice(1).map(Number);
                objData.vertices.push(partInfo);
            } else if (keyword == 'vn') {
                partInfo = parts.slice(1).map(Number);
                objData.normals.push(partInfo);
            } else if (keyword == 'vt') {
                partInfo = parts.slice(1).map(Number);
                objData.textures.push(partInfo);
            } else if (keyword == 'o' && grouped == 'object') {
                group = parts.slice(1).join(' ');
            } else if (keyword == 'f') {
                for (let i = 2; i < parts.length - 1; i++) {
                    this.parseFace(['f', parts[1], parts[i], parts[i + 1]], objData, getArrays());
                }
            } else if (keyword == 'usemtl') {
                this.materialNameInUse = parts[1];
                this.materialInUse = this.materials[parts[1]];
                if (grouped == 'material') group = parts[1];
            }
        });

        //console.log("ATTRIBUTES:")
        //console.log(arrays);

        //console.log("OBJ DATA:")
        //console.log(objData);

        return groups;
    }

    /*
     * Read the contents of an MTL file received as a string
     * Return an object containing all the materials described inside,
     * with their illumination attributes.
     */
    loadMtl(mtlString: string): void {
        let currentMtl: Material = {};

        let lines = mtlString.split('\n');
        lines.forEach(line => {
            const parts = line.trim().split(/\s+/);
            const keyword = parts[0];
            const values = parts.slice(1).map(Number);

            if (keyword == 'newmtl') {
                currentMtl = {};
                this.materials[parts[1]] = currentMtl;
            } else if (keyword == 'Ns') {
                currentMtl.Ns = values[0];
            } else if (keyword == 'Ka') {
                currentMtl.Ka = values;
            } else if (keyword == 'Kd') {
                currentMtl.Kd = values;
            } else if (keyword == 'Ks') {
                currentMtl.Ks = values;
            } else if (keyword == 'Ke') {
                currentMtl.Ke = values;
            } else if (keyword == 'map_Kd') {
                currentMtl.mapKd = parts.slice(1).join(' ');
            }
        });
    }
}
