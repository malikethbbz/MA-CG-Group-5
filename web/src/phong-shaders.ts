export const MAX_SIGNAL_LIGHTS = 14;

export const vertexShaderSource = `#version 300 es
in vec3 a_position;
in vec3 a_normal;
in vec4 a_color;
in vec2 a_texCoord;
uniform mat4 u_world;
uniform mat4 u_normalMat;
uniform mat4 u_worldViewProjection;
uniform vec4 u_color;
out vec3 v_worldPosition;
out vec3 v_normal;
out vec4 v_color;
out vec2 v_texCoord;
void main() {
  gl_Position = u_worldViewProjection * vec4(a_position, 1.0);
  v_worldPosition = (u_world * vec4(a_position, 1.0)).xyz;
  v_normal = mat3(u_normalMat) * a_normal;
  v_color = a_color.a < 0.5 ? vec4(u_color.rgb, 1.0) : a_color;
  v_texCoord = a_texCoord;
}`;

// Iluminación Phong y materiales emisivos para conservar el color de las luces.
export const fragmentShaderSource = `#version 300 es
precision highp float;
in vec3 v_worldPosition;
in vec3 v_normal;
in vec4 v_color;
in vec2 v_texCoord;
uniform sampler2D u_texture;
uniform vec3 u_viewWorldPosition;
uniform bool u_emissive;
uniform int u_signalLightCount;
uniform vec3 u_signalPositions[${MAX_SIGNAL_LIGHTS}];
uniform vec3 u_signalColors[${MAX_SIGNAL_LIGHTS}];
out vec4 outColor;
void main() {
  vec3 material = v_color.a > 2.5 ? texture(u_texture, v_texCoord).rgb : v_color.rgb;
  if (u_emissive || (v_color.a > 1.5 && v_color.a < 2.5)) {
    outColor = vec4(material, 1.0);
    return;
  }
  vec3 normal = normalize(v_normal);
  vec3 lightDirection = normalize(vec3(0.55, 0.9, 0.45));
  float diffuse = max(dot(normal, lightDirection), 0.0);
  float specular = 0.0;
  if (diffuse > 0.0) {
    vec3 surfaceToView = normalize(u_viewWorldPosition - v_worldPosition);
    vec3 reflectedLight = reflect(-lightDirection, normal);
    specular = pow(max(dot(surfaceToView, reflectedLight), 0.0), 40.0);
  }
  vec3 ambient = vec3(0.62, 0.64, 0.70);
  vec3 lightColor = vec3(0.38, 0.39, 0.42);
  vec3 illumination = material * (ambient + diffuse * lightColor) + 0.16 * specular * lightColor;
  // Luces puntuales con atenuación, como en el ejemplo de iluminación del profesor.
  for (int i = 0; i < ${MAX_SIGNAL_LIGHTS}; i++) {
    if (i >= u_signalLightCount) break;
    vec3 surfaceToLight = u_signalPositions[i] - v_worldPosition;
    float distanceToLight = length(surfaceToLight);
    vec3 lightDir = surfaceToLight / max(distanceToLight, 0.0001);
    float attenuation = 1.0 / (1.0 + 0.4 * distanceToLight + 0.5 * distanceToLight * distanceToLight);
    float signalDiffuse = max(dot(normal, lightDir), 0.0);
    illumination += material * u_signalColors[i] * signalDiffuse * attenuation;
  }
  outColor = vec4(illumination, 1.0);
}`;
