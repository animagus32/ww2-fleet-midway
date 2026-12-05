varying vec3 ray;
void main(){gl_FragColor=vec4(skyAt(normalize(ray),true),1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
}
